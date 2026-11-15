#!/usr/bin/env node
/**
 * Capture report-plot mockup screenshots.
 * Requires: docs/report-plots served on PORT (default 8765), and Playwright + Chromium.
 *
 *   cd docs/report-plots && python3 -m http.server 8765 --bind 127.0.0.1
 *   node capture_screenshots.mjs
 */
import { chromium } from "playwright";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const outDir = path.join(__dirname, "screenshots");
const port = process.env.PORT || "8765";
const exe =
  process.env.CHROMIUM_PATH ||
  ["/usr/lib/chromium/chromium", "/usr/bin/chromium", "/usr/bin/google-chrome"].find((p) =>
    fs.existsSync(p),
  );

fs.mkdirSync(outDir, { recursive: true });

const pages = [
  ["index.html", "00-full-report.png", true],
  ["01-overview.html", "01-overview.png", false],
  ["02-topology.html", "02-topology.png", false],
  ["03-traffic-timeline.html", "03-traffic-timeline.png", false],
  ["04-packet-distribution.html", "04-packet-distribution.png", false],
  ["05-delivery.html", "05-delivery.png", false],
  ["06-range-sensitivity.html", "06-range-sensitivity.png", false],
  ["07-oms-sa.html", "07-oms-sa.png", false],
  ["08-scenario-compare.html", "08-scenario-compare.png", false],
];

const browser = await chromium.launch({
  headless: true,
  executablePath: exe,
  args: ["--no-sandbox", "--disable-gpu"],
});
const context = await browser.newContext({
  viewport: { width: 1400, height: 900 },
  deviceScaleFactor: 1,
});
const page = await context.newPage();
for (const [html, file, full] of pages) {
  const url = `http://127.0.0.1:${port}/pages/${html}`;
  await page.goto(url, { waitUntil: "networkidle", timeout: 60000 });
  await page.waitForTimeout(400);
  const dest = path.join(outDir, file);
  await page.screenshot({ path: dest, fullPage: full });
  console.log("wrote", dest);
}
await browser.close();
