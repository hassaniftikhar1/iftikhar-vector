import { test, expect } from "@playwright/test";

test("inspect paper lab and persist emergency pause", async ({page})=>{
  await page.goto("http://127.0.0.1:8000/quanth/");
  await expect(page.locator("#mode")).toContainText("SYNTHETIC");
  for (const button of await page.locator("nav button").all()) {
    await button.click();
    await expect(page.locator("h1")).toHaveText(await button.innerText());
    await expect(page.locator("#body section").first()).toBeVisible();
  }
  await page.getByText("Pause engine").click();
  await expect(page.getByText("Resume checks")).toBeVisible();
  await page.reload();
  await page.getByText("Resume checks").click();
  await expect(page.getByText("Pause engine")).toBeVisible();
});
