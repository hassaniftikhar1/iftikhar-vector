import { test, expect } from "@playwright/test";

test("local research workspace supports its core flows", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Market overview" })).toBeVisible();
  await expect(page.getByText("Demo workspace")).toBeVisible();
  await expect(page.getByText("Synthetic demo", { exact: false }).first()).toBeVisible();
  await page.screenshot({path: "test-results/overview.png", fullPage: true});

  await page.getByRole("button", { name: "Edit watchlist" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.getByPlaceholder("Search ticker or company…").fill("JPM");
  await page.getByRole("button", {name: /JPM.*JPMorgan/}).click();
  await page.getByRole("button", {name: "Save watchlist"}).click();
  await expect(page.getByRole("dialog")).toHaveCount(0);

  await page.getByRole("button", { name: "Stock screener", exact: true }).click();
  await expect(page.getByRole("heading", {name:"Stock screener"})).toBeVisible();
  await page.getByRole("button", {name:"Technical analysis",exact:true}).click();
  await expect(page.getByText("ATR 14")).toBeVisible();
  await page.getByRole("button", {name:"Forecasts",exact:true}).click();
  await page.getByRole("button", {name:"Run simulation"}).click();
  await expect(page.getByText("Bear · 5th percentile")).toBeVisible();
  await page.getByRole("button", {name:"Backtesting",exact:true}).click();
  await page.getByRole("button", {name:"Run backtest"}).click();
  await expect(page.getByRole("heading", {name:"Backtest results"})).toBeVisible();
  await page.getByRole("button", {name:"Wealth simulator",exact:true}).click();
  await page.getByRole("button", {name:"Calculate projection"}).click();
  await expect(page.getByRole("heading", {name:"Wealth projection"})).toBeVisible();

  await page.getByRole("button", {name:"Portfolio",exact:true}).click();
  await page.getByRole("button", {name:"Add entry"}).click();
  await expect(page.getByRole("row", {name:/deposit/})).toBeVisible();
  await page.getByRole("button", {name:"Alerts",exact:true}).click();
  await page.getByRole("button", {name:"Create alert"}).click();
  await expect(page.getByRole("row", {name:/AAPL/})).toBeVisible();
  expect(errors).toEqual([]);
});
