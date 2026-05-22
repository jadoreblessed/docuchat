import { test, expect } from "@playwright/test";
import path from "path";

const BASE_URL = "http://localhost:3000";
const API_URL = "http://localhost:8000";

test.describe("DocuChat UI", () => {
  test("page loads with upload and chat sections", async ({ page }) => {
    await page.goto(BASE_URL);
    await expect(page.getByText("DocuChat")).toBeVisible();
    await expect(page.getByTestId("upload-section")).toBeVisible();
    await expect(page.getByTestId("chat-section")).toBeVisible();
  });

  test("health endpoint is reachable", async ({ request }) => {
    const response = await request.get(`${API_URL}/health`);
    expect(response.status()).toBe(200);
    const body = await response.json();
    expect(body.status).toBe("ok");
  });

  test("upload non-pdf shows error", async ({ page }) => {
    await page.goto(BASE_URL);

    // Intercept the API call
    await page.route(`${API_URL}/documents/upload`, async (route) => {
      await route.fulfill({
        status: 415,
        body: JSON.stringify({ detail: "Unsupported file type" }),
      });
    });

    const fileInput = page.getByTestId("file-input");
    await fileInput.setInputFiles({
      name: "test.txt",
      mimeType: "text/plain",
      buffer: Buffer.from("not a pdf"),
    });

    await page.getByTestId("upload-btn").click();
    await expect(page.getByTestId("error-message")).toBeVisible();
  });

  test("empty question shows validation error", async ({ page }) => {
    await page.goto(BASE_URL);
    await page.getByTestId("question-input").fill("");
    await page.getByTestId("ask-btn").click();
    await expect(page.getByTestId("question-error")).toBeVisible();
  });
});
