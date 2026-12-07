// @ts-check
// Post-deployment smoke tests against a live URL (SMOKE_URL); no local server.
const { defineConfig, devices } = require('@playwright/test');

module.exports = defineConfig({
  testDir: 'e2e',
  testMatch: /smoke\.spec\.js/,
  retries: 1, // network blips against a live URL only
  reporter: [['list'], ['json', { outputFile: 'reports/smoke-results.json' }]],
  outputDir: 'reports/smoke-artifacts',
  use: { baseURL: process.env.SMOKE_URL, screenshot: 'only-on-failure', trace: 'retain-on-failure' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
