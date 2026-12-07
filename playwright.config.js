// @ts-check
const { defineConfig, devices } = require('@playwright/test');

const PORT = process.env.PORT || '8000';
const BASE_URL = process.env.BASE_URL || `http://127.0.0.1:${PORT}`;

module.exports = defineConfig({
  testDir: 'e2e',
  testMatch: /.*\.spec\.js/,
  testIgnore: /smoke\.spec\.js/,
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 0, // no retries: a flaky pass must not hide a genuine failure
  reporter: [
    ['list'],
    ['html', { outputFolder: 'reports/playwright-html', open: 'never' }],
    ['junit', { outputFile: `reports/playwright-junit-${process.env.PW_REPORT_TAG || 'local'}.xml` }],
    ['json', { outputFile: `reports/playwright-results-${process.env.PW_REPORT_TAG || 'local'}.json` }],
  ],
  outputDir: 'reports/playwright-artifacts',
  use: {
    baseURL: BASE_URL,
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
  ],
  webServer: {
    command: 'python -m cats.server',
    url: `${BASE_URL}/health`, // Playwright waits for the health endpoint before testing
    reuseExistingServer: !process.env.CI,
    timeout: 30_000,
    env: { HOST: '127.0.0.1', PORT, LOG_LEVEL: 'WARNING' },
  },
});
