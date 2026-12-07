// @ts-check
// Automated accessibility checks (axe-core + Playwright). These cover only the subset of WCAG 2.2 A/AA
// that can be detected automatically; they do NOT demonstrate full WCAG compliance. See docs/ACCESSIBILITY.md.
const fs = require('fs');
const path = require('path');
const { test, expect } = require('@playwright/test');
const AxeBuilder = require('@axe-core/playwright').default;

const WCAG_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const REPORT_DIR = path.join(__dirname, '..', 'reports', 'accessibility');

const OPS = [
  { name: 'Evaluate', op: 'evaluate' },
  { name: 'Get Charges', op: 'get-charges' },
  { name: 'Get Available Catalogue', op: 'get-available-catalogue' },
  { name: 'Refund', op: 'refund' },
];

const REMEDIATION = {
  'color-contrast': 'Increase the foreground/background contrast to at least 4.5:1 (3:1 for large text) without changing the hue of the brand palette.',
};

async function open(page, name) {
  await page.goto('/');
  await expect(page.locator('#status')).toHaveText('API connected');
  await page.getByRole('button', { name: new RegExp(`^${name}`) }).click();
  await expect(page.locator('#op-title')).toHaveText(name);
}

async function run(page, op) {
  await Promise.all([
    page.waitForResponse(r => r.url().endsWith(`/api/v1/${op}`) && r.request().method() === 'POST'),
    page.locator('#run').click(),
  ]);
  await expect(page.locator('#response-json')).not.toHaveText('—');
}

/** Run axe, write a JSON report, and return violations. */
async function scan(page, testInfo, label, extra = {}) {
  const results = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  const violations = results.violations.map(v => ({
    ruleId: v.id,
    impact: v.impact,
    description: v.description,
    wcagTags: v.tags.filter(t => t.startsWith('wcag')),
    helpUrl: v.helpUrl,
    remediation: REMEDIATION[v.id] || v.help,
    affectedElements: v.nodes.map(n => ({
      target: n.target, html: n.html, failureSummary: n.failureSummary,
    })),
  }));
  const report = {
    scenario: label,
    browser: testInfo.project.name,
    url: page.url(),
    axeVersion: results.testEngine.version,
    standard: 'WCAG 2.2 Level A and AA (automated rules only)',
    timestamp: new Date().toISOString(),
    summary: {
      violations: violations.length,
      passes: results.passes.length,
      incomplete: results.incomplete.length,
      inapplicable: results.inapplicable.length,
      byImpact: violations.reduce((a, v) => ({ ...a, [v.impact]: (a[v.impact] || 0) + 1 }), {}),
    },
    violations,
    incomplete: results.incomplete.map(i => ({ ruleId: i.id, impact: i.impact, help: i.help, nodes: i.nodes.length })),
    ...extra,
  };
  fs.mkdirSync(REPORT_DIR, { recursive: true });
  fs.writeFileSync(path.join(REPORT_DIR, `${label.replace(/[^a-z0-9]+/gi, '-').toLowerCase()}.json`), JSON.stringify(report, null, 2));
  return violations;
}

const fmt = vs => vs.map(v => `${v.ruleId} (${v.impact}): ${v.affectedElements.map(e => e.target.join(' ')).join(', ')}`).join('\n');

test.describe('axe-core WCAG 2.2 A/AA scans', () => {
  for (const { name, op } of OPS) {
    test(`${name}: initial state`, async ({ page }, testInfo) => {
      await open(page, name);
      const v = await scan(page, testInfo, `${op}-initial`);
      expect(v, fmt(v)).toEqual([]);
    });

    test(`${name}: API response state`, async ({ page }, testInfo) => {
      await open(page, name);
      await run(page, op);
      const v = await scan(page, testInfo, `${op}-response`);
      expect(v, fmt(v)).toEqual([]);
    });
  }

  test('Evaluate: invalid combination (business rule failure) state', async ({ page }, testInfo) => {
    await open(page, 'Evaluate');
    await page.locator('#products').getByLabel('Premium TV').check();
    await run(page, 'evaluate');
    await expect(page.locator('#result')).toHaveClass(/bad/);
    const v = await scan(page, testInfo, 'evaluate-invalid');
    expect(v, fmt(v)).toEqual([]);
  });

  test('Refund: request error (HTTP 400) state', async ({ page }, testInfo) => {
    await open(page, 'Refund');
    await page.locator('.end-date').first().fill('2026-11-01');
    await run(page, 'refund');
    await expect(page.locator('#result h3')).toHaveText('Request error');
    const v = await scan(page, testInfo, 'refund-error');
    expect(v, fmt(v)).toEqual([]);
  });

  test('API unavailable state', async ({ page }, testInfo) => {
    await page.route('**/api/v1/catalogue', r => r.abort());
    await page.goto('/');
    await expect(page.locator('#status')).toHaveText('API unavailable');
    const v = await scan(page, testInfo, 'api-unavailable');
    expect(v, fmt(v)).toEqual([]);
  });

  test('Reflow at 320px (400% zoom equivalent) has no violations', async ({ page }, testInfo) => {
    await page.setViewportSize({ width: 320, height: 640 });
    await open(page, 'Refund');
    const v = await scan(page, testInfo, 'refund-320px');
    expect(v, fmt(v)).toEqual([]);
  });
});

test.describe('Keyboard, focus and semantics', () => {
  test('all operation buttons are reachable by keyboard and activate with Enter/Space', async ({ page }) => {
    await open(page, 'Evaluate');
    await page.locator('nav button').first().focus();
    await page.keyboard.press('Tab');
    await expect(page.locator('nav button').nth(1)).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page.locator('#op-title')).toHaveText('Get Charges');
    await page.keyboard.press('Tab');
    await page.keyboard.press('Space');
    await expect(page.locator('#op-title')).toHaveText('Get Available Catalogue');
  });

  test('a form can be completed and submitted using the keyboard only', async ({ page }) => {
    await open(page, 'Evaluate');
    await page.locator('#run').focus();
    await Promise.all([
      page.waitForResponse(r => r.url().endsWith('/api/v1/evaluate')),
      page.keyboard.press('Enter'),
    ]);
    await expect(page.locator('#result h3')).toHaveText('Valid combination');
  });

  test('focused controls have a visible focus indicator', async ({ page }) => {
    await open(page, 'Evaluate');
    const targets = ['nav button', '#segment', '#products input', '#run', '#example', 'summary'];
    await page.locator('body').click({ position: { x: 1, y: 1 } });
    for (const sel of targets) {
      // Tab until the target is focused so :focus-visible (keyboard modality) applies.
      for (let i = 0; i < 60 && !(await page.locator(sel).first().evaluate(el => el === document.activeElement)); i++) {
        await page.keyboard.press('Tab');
      }
      const outline = await page.locator(sel).first().evaluate(el => {
        const s = getComputedStyle(el);
        return { width: parseFloat(s.outlineWidth), style: s.outlineStyle };
      });
      expect(outline.style, `${sel} outline style`).not.toBe('none');
      expect(outline.width, `${sel} outline width`).toBeGreaterThanOrEqual(2);
    }
  });

  test('every form control has an accessible name', async ({ page }) => {
    await open(page, 'Refund');
    for (const op of ['Evaluate', 'Get Charges', 'Get Available Catalogue', 'Refund']) {
      await page.getByRole('button', { name: new RegExp(`^${op}`) }).click();
      const unnamed = await page.evaluate(() =>
        [...document.querySelectorAll('input, select, button, summary')]
          .filter(e => e.offsetParent !== null)
          .filter(e => {
            const labelled = e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') ||
              (e.labels && e.labels.length) || e.textContent.trim();
            return !labelled;
          }).map(e => e.outerHTML.slice(0, 80)));
      expect(unnamed, `unnamed controls in ${op}`).toEqual([]);
    }
  });

  test('landmarks, language, title and a single h1 are present', async ({ page }) => {
    await open(page, 'Evaluate');
    await expect(page.locator('html')).toHaveAttribute('lang', 'en-GB');
    await expect(page).toHaveTitle(/CATS/);
    await expect(page.locator('header')).toHaveCount(1);
    await expect(page.locator('main')).toHaveCount(1);
    await expect(page.locator('footer')).toHaveCount(1);
    await expect(page.locator('nav[aria-label]')).toHaveCount(1);
    await expect(page.locator('h1')).toHaveCount(1);
  });

  test('header text over the brand gradient is opaque white (>= 4.5:1 on every gradient stop)', async ({ page }) => {
    // axe cannot evaluate text over a gradient and reports it as "incomplete", so it is asserted explicitly.
    // Contrast of #fff against the darkest-contrast stop (#ED013A / #E50481) is 4.5:1 or better.
    await page.goto('/');
    for (const sel of ['.brand strong', '.brand small', '.env']) {
      const colour = await page.locator(sel).first().evaluate(el => getComputedStyle(el).color);
      expect(colour, sel).toBe('rgb(255, 255, 255)');
    }
  });

  test('a skip link to the main content is the first focusable element', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('#status')).toHaveText('API connected');
    await page.keyboard.press('Tab');
    const skip = page.locator('a.skip-link');
    await expect(skip).toBeFocused();
    await expect(skip).toBeVisible();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/#main$/);
  });

  test('operation buttons expose their selected state via aria-pressed', async ({ page }) => {
    await open(page, 'Evaluate');
    await expect(page.getByRole('button', { name: /^Evaluate/ })).toHaveAttribute('aria-pressed', 'true');
    await expect(page.getByRole('button', { name: /^Refund/ })).toHaveAttribute('aria-pressed', 'false');
    await page.getByRole('button', { name: /^Refund/ }).click();
    await expect(page.getByRole('button', { name: /^Refund/ })).toHaveAttribute('aria-pressed', 'true');
    await expect(page.getByRole('button', { name: /^Evaluate/ })).toHaveAttribute('aria-pressed', 'false');
  });

  test('results are announced through a polite live region', async ({ page }) => {
    await open(page, 'Evaluate');
    const region = page.locator('#result');
    await expect(region).toHaveAttribute('aria-live', 'polite');
    await run(page, 'evaluate');
    await expect(region).toContainText('Valid combination');
  });

  test('errors are identified in text and not by colour alone; status is announced', async ({ page }) => {
    await open(page, 'Refund');
    await page.locator('.end-date').first().fill('2026-11-01');
    await run(page, 'refund');
    const result = page.locator('#result');
    await expect(result).toHaveClass(/bad/);
    await expect(result).toContainText('Request error');
    await expect(result).toContainText('end_date must be after period_start');
    // Error results must be announced assertively, as a role=alert, rather than only visually.
    await expect(result).toHaveAttribute('role', 'alert');
  });

  test('the API connection status is exposed as a status region', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('.env')).toHaveAttribute('role', 'status');
  });

  test('scrollable JSON panels are keyboard focusable', async ({ page }) => {
    await open(page, 'Evaluate');
    await run(page, 'evaluate');
    const tabindex = await page.locator('#response-json').getAttribute('tabindex');
    expect(tabindex).toBe('0');
  });

  test('touch targets for primary controls are at least 24x24 CSS px (WCAG 2.5.8)', async ({ page }) => {
    await open(page, 'Evaluate');
    // The checkbox itself is 16px, but its whole <label class="choice"> row is the click target.
    for (const sel of ['nav button', '#run', '#example', '#segment', '#products .choice']) {
      const box = await page.locator(sel).first().boundingBox();
      expect(box.width, `${sel} width`).toBeGreaterThanOrEqual(24);
      expect(box.height, `${sel} height`).toBeGreaterThanOrEqual(24);
    }
  });
});
