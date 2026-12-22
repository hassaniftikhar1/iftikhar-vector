import { defineConfig } from "@playwright/test";
import { tmpdir } from "node:os";
import { join } from "node:path";

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  use: {
    baseURL: "http://127.0.0.1:5173",
    headless: true,
    launchOptions: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE } : {}
  },
  webServer: [
    {
      command: "python3 -m uvicorn vector_app.main:app --app-dir ../backend --host 127.0.0.1 --port 8000",
      url: "http://127.0.0.1:8000/api/v1/status",
      env: { QUANTH_MODE:"demo", QUANTH_DB:join(tmpdir(), `quanth-${process.pid}.db`), VECTOR_MODE: "demo", VECTOR_DB: join(tmpdir(), `iftikhar-vector-e2e-${process.pid}.sqlite`), FINNHUB_TOKEN: "", SEC_USER_AGENT: "" },
      reuseExistingServer: false
    },
    { command: "npm run dev", url: "http://127.0.0.1:5173", reuseExistingServer: false }
  ]
});
