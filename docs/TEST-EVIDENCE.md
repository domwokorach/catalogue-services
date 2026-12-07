# Test evidence and requirements traceability

Automated evidence for CATS is produced by the [CATS CI Pipeline](../.github/workflows/ci.yml) on every push and pull request. Each run publishes the test log and coverage summary to the workflow summary page, and uploads artefacts (retained 30 days): `CATS-Test-Evidence` (test log, JUnit XML, coverage text/XML/JSON/HTML), `CATS-Playwright-<browser>` (HTML report, JUnit, screenshots and traces of failures), `CATS-Accessibility-Reports` (axe JSON per scenario) and `CATS-Deployment-Validation`. Each job also writes a summary with commit SHA, timestamp, counts and gate status. **The GitHub Actions run history is the authoritative record; figures below are from a local run and must be refreshed from CI.**

Reproduce locally:

```sh
python -m pip install -r requirements-dev.txt
coverage run --source=cats -m xmlrunner discover -s tests -o reports/junit && coverage report --fail-under=90
npm ci && npx playwright install
npx playwright test e2e/functional.spec.js      # 27 tests x 3 browsers
npx playwright test e2e/accessibility.spec.js --project=chromium
```

## Requirements traceability matrix

Requirement IDs are illustrative demo identifiers, not an official Sky numbering scheme.
"Python" = `tests/`; "E2E" = `e2e/functional.spec.js` (Chromium, Firefox, WebKit); "A11y" = `e2e/accessibility.spec.js`.

| Req ID | Business requirement | Test scenario | Expected result | Automated test(s) |
|---|---|---|---|---|
| CATS-001 | Evaluate | Valid combination | Accepted; £40.00/month after £15.00 savings | Python: `test_valid_discounted_basket`, `test_prerequisite`, `test_all_four_endpoints`. E2E: Evaluate › example basket is valid |
| CATS-002 | Evaluate | Conflicting products, missing prerequisite, wrong segment | Rejected (`PRODUCT_CONFLICT` etc.) | Python: `test_conflicting_packages`, `test_segment_and_offer`, `test_owned_product`. E2E: Evaluate › conflicting TV / add-on without prerequisite / offer not available to segment / mobile SIM for new customer |
| CATS-003 | Get Charges | Price without eligibility | £65.00 for conflicting TV; £40.00 with £15.00 discount; unpriceable basket flagged | Python: `test_get_charges_bypasses_eligibility`. E2E: Get Charges › all three scenarios |
| CATS-004 | Get Available Catalogue | Eligible products/offers by segment | Existing customer with TV Basic: Broadband, Sports, Cinema, Mobile, Fibre and Loyalty Sports offers; new customer: no Mobile/existing-only offer | Python: `test_gac_new_and_existing`, `test_every_advertised_gac_basket_evaluates_valid`. E2E: Get Available Catalogue › both scenarios |
| CATS-005 | Refund | Mid-period cancellation | £28.38 (16/31 days, per-line rounding); full refund on start date; £0 after paid-through date | Python: `test_partial_refund`, `test_full_and_zero`, `test_round_half_up`, `test_leap_year`. E2E: Refund › example / start date / after end |
| CATS-006 | API validation and error handling | Invalid input, wrong method/type, server/network failure | 400/404/405/415 from API; user-visible "Request error" | Python: `test_business_rejection_and_http_errors`, `test_malformed_inputs`, `test_invalid_refund`. E2E: Refund › invalid date range / duplicate lines; Error handling and API contract (4 tests) |
| CATS-007 | Service availability | Health, readiness, connectivity | `/health` 200 `{"status":"ok"}` with `X-Request-ID`; UI shows "API connected" or "API unavailable" | Python: `test_health_and_catalogue`, `test_concurrent_health_smoke`. E2E: API connectivity (3 tests). CI: Docker job (`/health`, `HEALTHCHECK`). Post-deploy smoke |
| CATS-008 | Responsive design | 320–1280px | No horizontal overflow; single-column on narrow screens; operations work | E2E: Responsive design (4 tests). A11y: reflow at 320px |
| CATS-009 | WCAG 2.2 A/AA (automated subset) | axe scans of 4 operations x initial/response states, error, invalid, unavailable, 320px | Zero violations | A11y: axe-core WCAG 2.2 A/AA scans (12 tests) |
| CATS-010 | Keyboard, focus, semantics, announcements | Tab/Enter/Space, focus outline, accessible names, skip link, aria-pressed, live regions, error identification, target size | All pass | A11y: Keyboard, focus and semantics (13 tests) |
| CATS-011 | Production deployment is safe | Deploy only from `master` after gates; smoke after deploy | Live site passes smoke tests | CI: deploy job conditions; `e2e/smoke.spec.js` |
| CATS-012 | Quality gates | No tests / <90% coverage / failing tests fail the build | Job fails | `scripts/ci_summary.py unit`, `coverage report --fail-under=90` |

Manual accessibility verification (VoiceOver, keyboard, zoom): see the checklist in [ACCESSIBILITY.md](ACCESSIBILITY.md). It has not been recorded as executed in this repository.

## Latest local execution

Local run, 2026-12-07 (macOS, Python 3.13, Playwright 1.65):

| Suite | Result |
|---|---|
| Python unit + HTTP | 33 tests, all passing; statement coverage 99.01% (301/304); 90% gate met |
| Playwright functional, Chromium | 27/27 passed |
| Playwright functional, WebKit | 27/27 passed |
| Playwright functional, Firefox | 27/27 passed in an earlier full run; in a later run under heavy machine load (load average > 100) 4 tests timed out, and the same tests passed when re-run with one worker. Treat CI as the authority |
| Accessibility (Chromium) | 25/25 passed; 12 axe scans, 0 violations (after the fixes in ACCESSIBILITY.md; the first scan found 1 serious violation) |
| Smoke (against a local server) | 5/5 passed |

The post-deployment smoke and deployment jobs have not been executed yet: they need the Vercel secrets described in [CI-CD.md](CI-CD.md) and a push to `master`.
