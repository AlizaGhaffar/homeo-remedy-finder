import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  // next dev compiles each route on first visit, which can take several seconds.
  expect: { timeout: 30_000 },
  use: { baseURL: "http://127.0.0.1:3100", trace: "retain-on-failure" },
  projects: [{ name: "tablet", use: { ...devices["iPad (gen 7) landscape"], browserName: "chromium" } }],
  webServer: [
    {
      command: "node e2e/backend-server.mjs",
      url: "http://127.0.0.1:8100/api/health",
      timeout: 120_000,
      reuseExistingServer: false,
    },
    {
      command: "npx next dev --hostname 127.0.0.1 --port 3100",
      url: "http://127.0.0.1:3100/",
      env: { BACKEND_URL: "http://127.0.0.1:8100" },
      timeout: 180_000,
      reuseExistingServer: false,
    },
  ],
});
