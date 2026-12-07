// @ts-check
// Post-deployment smoke tests: run against SMOKE_URL after Vercel deployment.
const { test, expect } = require('@playwright/test');

test('health endpoint is up', async ({ request }) => {
  const res = await request.get('/health');
  expect(res.status()).toBe(200);
  expect(await res.json()).toEqual({ status: 'ok' });
});

test('application loads and connects to the API', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('h1')).toHaveText('Explore the catalogue.');
  await expect(page.locator('#status')).toHaveText('API connected');
});

test('Evaluate returns correct charges on the deployed API', async ({ request }) => {
  const res = await request.post('/api/v1/evaluate', {
    data: { customer: { segment: 'new', active_products: [] }, products: ['TV_BASIC', 'BROADBAND'], offers: ['WELCOME10', 'FIBRE5'] },
  });
  expect(res.status()).toBe(200);
  const body = await res.json();
  expect(body.valid).toBe(true);
  expect(body.charges.total_monthly_pence).toBe(4000);
});

test('Refund returns correct prorated amount on the deployed API', async ({ request }) => {
  const res = await request.post('/api/v1/refund', {
    data: { cancellation_date: '2026-12-16', items: [
      { product_id: 'TV_BASIC', period_start: '2026-12-01', end_date: '2027-01-01', paid_pence: 2500 },
      { product_id: 'BROADBAND', period_start: '2026-12-01', end_date: '2027-01-01', paid_pence: 3000 }] },
  });
  expect(res.status()).toBe(200);
  expect((await res.json()).total_refund_pence).toBe(2838);
});

test('invalid requests are rejected', async ({ request }) => {
  const res = await request.post('/api/v1/evaluate', { data: 'nope', headers: { 'Content-Type': 'application/json' } });
  expect(res.status()).toBe(400);
});
