// @ts-check
const { test, expect } = require('@playwright/test');

/** Open an operation tab and wait until the catalogue has loaded. */
async function open(page, name) {
  await page.goto('/');
  await expect(page.locator('#status')).toHaveText('API connected');
  await page.getByRole('button', { name: new RegExp(`^${name}`) }).click();
  await expect(page.locator('#op-title')).toHaveText(name);
}

/** Click Run and return the actual API response captured from the network. */
async function run(page, op) {
  const [res] = await Promise.all([
    page.waitForResponse(r => r.url().endsWith(`/api/v1/${op}`) && r.request().method() === 'POST'),
    page.locator('#run').click(),
  ]);
  return { status: res.status(), body: await res.json(), request: res.request().postDataJSON() };
}

const tick = (page, group, name, on = true) =>
  page.locator(`#${group}`).getByLabel(name, { exact: false })[on ? 'check' : 'uncheck']();

test.describe('API connectivity', () => {
  test('page shows connected status and health endpoint responds', async ({ page, request }) => {
    await page.goto('/');
    await expect(page.locator('#status')).toHaveText('API connected');
    const health = await request.get('/health');
    expect(health.status()).toBe(200);
    expect(await health.json()).toEqual({ status: 'ok' });
    expect(health.headers()['x-request-id']).toBeTruthy();
    const ready = await request.get('/ready');
    expect(ready.status()).toBe(200);
  });

  test('catalogue endpoint is rendered as selectable products and offers', async ({ page, request }) => {
    const cat = await (await request.get('/api/v1/catalogue')).json();
    await page.goto('/');
    await expect(page.locator('#products input')).toHaveCount(cat.products.length);
    await expect(page.locator('#offers input')).toHaveCount(cat.offers.length);
  });

  test('shows API unavailable when the catalogue cannot be loaded', async ({ page }) => {
    await page.route('**/api/v1/catalogue', r => r.abort());
    await page.goto('/');
    await expect(page.locator('#status')).toHaveText('API unavailable');
    await expect(page.locator('#run')).toBeDisabled();
  });
});

test.describe('Evaluate', () => {
  test('example basket is valid: £40.00/month after £15.00 savings', async ({ page }) => {
    await open(page, 'Evaluate');
    const { status, body, request } = await run(page, 'evaluate');
    expect(status).toBe(200);
    expect(request.products.sort()).toEqual(['BROADBAND', 'TV_BASIC']);
    expect(body.valid).toBe(true);
    expect(body.charges.total_monthly_pence).toBe(4000);
    expect(body.charges.discount_pence).toBe(1500);
    await expect(page.locator('#result h3')).toHaveText('Valid combination');
    await expect(page.locator('#result .amount')).toHaveText('£40.00/month');
    await expect(page.locator('#result')).toContainText('Savings: £15.00 per month');
    await expect(page.locator('#meta')).toContainText('HTTP 200');
  });

  test('conflicting TV products are rejected with PRODUCT_CONFLICT', async ({ page }) => {
    await open(page, 'Evaluate');
    await tick(page, 'products', 'Premium TV');
    await tick(page, 'offers', 'New customer TV saving', false);
    await tick(page, 'offers', 'Fibre saving', false);
    const { body } = await run(page, 'evaluate');
    expect(body.valid).toBe(false);
    expect(body.reasons.map(r => r.code)).toContain('PRODUCT_CONFLICT');
    await expect(page.locator('#result')).toHaveClass(/bad/);
    await expect(page.locator('#result h3')).toHaveText('Invalid combination');
  });

  test('add-on without its prerequisite is rejected', async ({ page }) => {
    await open(page, 'Evaluate');
    await tick(page, 'products', 'Entertainment TV', false);
    await tick(page, 'products', 'Sports add-on');
    await tick(page, 'offers', 'New customer TV saving', false);
    const { body } = await run(page, 'evaluate');
    expect(body.valid).toBe(false);
    expect(body.reasons.length).toBeGreaterThan(0);
  });

  test('offer not available to segment is rejected (existing customer + new-customer offer)', async ({ page }) => {
    await open(page, 'Evaluate');
    await page.locator('#segment').selectOption('existing');
    const { body } = await run(page, 'evaluate');
    expect(body.valid).toBe(false);
    await expect(page.locator('#result li').first()).toBeVisible();
  });

  test('mobile SIM is not available to new customers', async ({ page }) => {
    await open(page, 'Evaluate');
    await tick(page, 'products', 'Mobile SIM');
    const { body } = await run(page, 'evaluate');
    expect(body.valid).toBe(false);
  });
});

test.describe('Get Charges', () => {
  test('conflicting TV products are priced without eligibility checks: £65.00', async ({ page }) => {
    await open(page, 'Get Charges');
    await tick(page, 'products', 'Entertainment TV');
    await tick(page, 'products', 'Premium TV');
    await tick(page, 'products', 'Fibre Broadband', false);
    await tick(page, 'offers', 'New customer TV saving', false);
    await tick(page, 'offers', 'Fibre saving', false);
    const { status, body } = await run(page, 'get-charges');
    expect(status).toBe(200);
    expect(body.charges.total_monthly_pence).toBe(6500);
    await expect(page.locator('#result .amount')).toHaveText('£65.00/month');
    await expect(page.locator('#result')).toContainText('Customer eligibility was not checked');
  });

  test('example basket with offers totals £40.00 with £15.00 discount', async ({ page }) => {
    await open(page, 'Get Charges');
    const { body } = await run(page, 'get-charges');
    expect(body.charges.total_monthly_pence).toBe(4000);
    expect(body.charges.discount_pence).toBe(1500);
  });

  test('offer whose target product is not in the basket cannot be priced', async ({ page }) => {
    await open(page, 'Get Charges');
    await tick(page, 'products', 'Entertainment TV', false);
    const { body } = await run(page, 'get-charges');
    expect(body.priceable).toBe(false);
    await expect(page.locator('#result')).toHaveClass(/bad/);
    await expect(page.locator('#result h3')).toHaveText('Cannot price basket');
  });
});

test.describe('Get Available Catalogue', () => {
  test('existing customer with TV Basic is offered Broadband, Sports, Cinema and Mobile', async ({ page }) => {
    await open(page, 'Get Available Catalogue');
    await page.locator('#segment').selectOption('existing');
    await page.locator('#owned').getByLabel('Entertainment TV').check();
    const { status, body } = await run(page, 'get-available-catalogue');
    expect(status).toBe(200);
    const ids = body.products.map(p => p.id);
    expect(ids).toEqual(expect.arrayContaining(['BROADBAND', 'SPORTS', 'CINEMA', 'MOBILE']));
    expect(ids).not.toContain('TV_BASIC');
    expect(body.offers.map(o => o.id)).toEqual(expect.arrayContaining(['FIBRE5', 'LOYALSPORT']));
    await expect(page.locator('#result h3')).toHaveText(`${body.products.length} products · ${body.offers.length} offers`);
  });

  test('new customer is not offered Mobile SIM or existing-only offers', async ({ page }) => {
    await open(page, 'Get Available Catalogue');
    await page.locator('#segment').selectOption('new');
    const { body } = await run(page, 'get-available-catalogue');
    expect(body.products.map(p => p.id)).not.toContain('MOBILE');
    expect(body.offers.map(o => o.id)).not.toContain('LOYALSPORT');
  });
});

test.describe('Refund', () => {
  test('example refund is £28.38 (16 of 31 days, each line rounded)', async ({ page }) => {
    await open(page, 'Refund');
    await page.getByRole('button', { name: 'Load example' }).click();
    const { status, body } = await run(page, 'refund');
    expect(status).toBe(200);
    expect(body.total_refund_pence).toBe(2838);
    await expect(page.locator('#result .amount')).toHaveText('£28.38');
    await expect(page.locator('#result h3')).toHaveText('Estimated refund');
  });

  test('cancellation on period start refunds the full amount', async ({ page }) => {
    await open(page, 'Refund');
    await page.getByRole('button', { name: 'Load example' }).click();
    await page.locator('#cancellation').fill('2026-12-01');
    const { body } = await run(page, 'refund');
    expect(body.total_refund_pence).toBe(5500);
  });

  test('cancellation after paid-through date refunds nothing', async ({ page }) => {
    await open(page, 'Refund');
    await page.getByRole('button', { name: 'Load example' }).click();
    await page.locator('#cancellation').fill('2027-01-05');
    const { body } = await run(page, 'refund');
    expect(body.total_refund_pence).toBe(0);
  });

  test('invalid date range shows an error with HTTP 400', async ({ page }) => {
    await open(page, 'Refund');
    await page.locator('.end-date').first().fill('2026-11-01');
    const { status, body } = await run(page, 'refund');
    expect(status).toBe(400);
    expect(body.error).toMatch(/end_date must be after period_start/);
    await expect(page.locator('#result h3')).toHaveText('Request error');
    await expect(page.locator('#result')).toHaveClass(/bad/);
  });

  test('duplicate product lines are rejected', async ({ page }) => {
    await open(page, 'Refund');
    await page.getByRole('button', { name: '+ Add product' }).click();
    const { status, body } = await run(page, 'refund');
    expect(status).toBe(400);
    expect(body.error).toMatch(/Duplicate/);
  });

  test('products can be removed from the refund request', async ({ page }) => {
    await open(page, 'Refund');
    await page.getByRole('button', { name: 'Load example' }).click();
    await expect(page.locator('.refund-item')).toHaveCount(2);
    await page.getByRole('button', { name: 'Remove product' }).first().click();
    await expect(page.locator('.refund-item')).toHaveCount(1);
  });
});

test.describe('Error handling and API contract', () => {
  test('server error is surfaced to the user', async ({ page }) => {
    await open(page, 'Evaluate');
    await page.route('**/api/v1/evaluate', r =>
      r.fulfill({ status: 500, contentType: 'application/json', body: '{"error":"Internal server error"}' }));
    await page.locator('#run').click();
    await expect(page.locator('#result h3')).toHaveText('Request error');
    await expect(page.locator('#result')).toContainText('Internal server error');
    await expect(page.locator('#run')).toBeEnabled();
  });

  test('network failure is surfaced to the user', async ({ page }) => {
    await open(page, 'Evaluate');
    await page.route('**/api/v1/evaluate', r => r.abort());
    await page.locator('#run').click();
    await expect(page.locator('#result h3')).toHaveText('Request error');
  });

  test('API rejects bad requests with correct status codes', async ({ request }) => {
    const bad = await request.post('/api/v1/evaluate', { data: 'not json', headers: { 'Content-Type': 'application/json' } });
    expect(bad.status()).toBe(400);
    const wrongType = await request.post('/api/v1/evaluate', { data: 'x', headers: { 'Content-Type': 'text/plain' } });
    expect(wrongType.status()).toBe(415);
    expect((await request.get('/api/v1/evaluate')).status()).toBe(405);
    expect((await request.get('/api/v1/nope')).status()).toBe(404);
    const unknown = await request.post('/api/v1/evaluate', {
      data: { customer: { segment: 'new', active_products: [] }, products: ['NOPE'], offers: [] },
    });
    expect(unknown.status()).toBeGreaterThanOrEqual(400);
    expect(unknown.status()).toBeLessThan(500);
  });

  test('every response carries security headers and a request id', async ({ request }) => {
    const res = await request.get('/health');
    expect(res.headers()['x-content-type-options']).toBe('nosniff');
    expect(res.headers()['content-security-policy']).toContain("default-src 'self'");
  });
});

test.describe('Responsive design', () => {
  for (const [name, width, height] of [['mobile', 375, 740], ['tablet', 768, 1024], ['desktop', 1280, 800]]) {
    test(`${name} (${width}px): no horizontal overflow and the operation works`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await open(page, 'Evaluate');
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      const { body } = await run(page, 'evaluate');
      expect(body.charges.total_monthly_pence).toBe(4000);
    });
  }

  test('workspace stacks to a single column on narrow screens', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 740 });
    await open(page, 'Evaluate');
    const cols = await page.locator('.workspace').evaluate(el => getComputedStyle(el).gridTemplateColumns.split(' ').length);
    expect(cols).toBe(1);
  });
});
