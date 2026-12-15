import { expect, test } from "vitest";
import { previewApi } from "../src/preview-api";

test("public preview uses labelled synthetic data and supports sample watchlists", ()=>{
  const status=previewApi("/status") as {mode:string;market_configured:boolean};
  expect(status.mode).toBe("demo");
  expect(status.market_configured).toBe(false);
  const c=previewApi("/company/AAPL") as {quote:{mode:string;source:string};history:unknown[]};
  expect(c.quote.mode).toBe("demo");
  expect(c.quote.source).toBe("Synthetic demo");
  expect(c.history.length).toBeGreaterThan(200);
  expect(previewApi("/watchlist","PUT",{symbols:["AAPL","JPM"]})).toHaveLength(2);
  expect(()=>previewApi("/watchlist","PUT",{symbols:["INVALID"]})).toThrow();
});
test("public preview refuses credentials and private writes", ()=>{
  expect(()=>previewApi("/settings/alpaca","POST",{key_id:"test",secret_key:"test"})).toThrow();
  expect(()=>previewApi("/portfolio/transactions","POST",{})).toThrow();
});
