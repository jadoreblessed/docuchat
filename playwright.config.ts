import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests_e2e",
  timeout: 30_000,
  use: {
    baseURL: "http://localhost:3000",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  reporter: [["html", { open: "never" }], ["list"]],
});
