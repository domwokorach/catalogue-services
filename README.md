# 🚀 CATS — Explore the catalogue

**🌐 Live application: [catalogue-services.vercel.app](https://catalogue-services.vercel.app)**

<img width="1768" height="986" alt="Screenshot 2026-12-07 at 18 32 36" src="https://github.com/user-attachments/assets/dfe1015e-e7a7-4387-b9e0-d972fe03fb80" />

### Explore the catalogue Backend Microservice

[![CATS CI Pipeline](https://github.com/domwokorach/catalogue-services/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/domwokorach/catalogue-services/actions/workflows/ci.yml)
![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub_Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-enabled-2496ED?style=flat-square&logo=docker&logoColor=white)
![REST API](https://img.shields.io/badge/API-REST-009688?style=flat-square&logo=fastapi&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-supported-D24939?style=flat-square&logo=jenkins&logoColor=white)
![Playwright](https://img.shields.io/badge/E2E-Playwright-2EAD33?style=flat-square&logo=playwright&logoColor=white)
![Accessibility](https://img.shields.io/badge/a11y-axe--core_%2B_manual_checklist-663399?style=flat-square)

**Live application:** https://catalogue-services.vercel.app · **CI/CD runs:** [GitHub Actions](https://github.com/domwokorach/catalogue-services/actions)

A catalogue management microservice demonstrating product eligibility, offer validation, charge calculations and refund processing.

## ⚙️ Core API Capabilities

- 🔍 **Evaluate** — Product and offer eligibility validation.
- 💳 **Get Charges** — Product and offer charge calculations.
- 📦 **Get Available Catalogue (GAC)** — Available products and offers.
- 💰 **Refund** — Cancellation and refund calculations.


## Quick start

1. Extract the ZIP and open the `cats-demo` folder in PyCharm, IntelliJ (with Python support), or a terminal.
2. Install/select Python 3.11 or newer (tested with Python 3.13.5). There are no third-party runtime dependencies; no `pip install` is required.
3. From the project root run:

   ```sh
   python -m cats.server
   ```

   On systems where Python is named `python3`, substitute `python3`. On Windows, `py -3 -m cats.server` is another option.
4. Open **http://127.0.0.1:8000** in a browser. The demo is served by the microservice; do not open `index.html` directly. Press Ctrl+C in the terminal to stop it.

If port 8000 is occupied, set `PORT` before starting (e.g. `PORT=8001 python -m cats.server` in Bash or `$env:PORT='8001'; python -m cats.server` in PowerShell), then use that port in the browser. Default binding is localhost. In PyCharm, configure a Python run configuration with module name `cats.server` and working directory set to the project root.

## Operations

| Operation | REST endpoint | Behaviour |
|---|---|---|
| Evaluate | POST `/api/v1/evaluate` | Validate customer segment, ownership, prerequisites, conflicts and offers. Return charges only for valid combinations. |
| Get Charges | POST `/api/v1/get-charges` | Calculate charges without customer eligibility checks. Still check offer targets and stacking to ensure the basket can be priced. |
| Get Available Catalogue (GAC) | POST `/api/v1/get-available-catalogue` | Return eligible products, supporting purchase combinations and eligible offers. |
| Refund | POST `/api/v1/refund` | Calculate unused prepaid value per product, using actual billing-period dates. |

Additional GET endpoints: `/api/v1/catalogue` (fictional master catalogue), `/health`, `/ready`.

### Try these scenarios

| Demo operation | Input | Expected result |
|---|---|---|
| Evaluate | Load example: new customer; TV Basic and Broadband; Welcome and Fibre offers | Valid; £40.00 per month after £15.00 savings |
| Evaluate | Select TV Basic and TV Premium; deselect offers | Invalid: conflicting TV products |
| Get Charges | Same conflicting TV products, no offers | £65.00 per month; eligibility not checked |
| GAC | Load example: existing customer with TV Basic | Broadband, Sports, Cinema and Mobile; Fibre and Loyalty Sports offers |
| Refund | Load example: £25 TV and £30 broadband, paid 1 December 2026 to 1 January 2027, cancelled 16 December 2026 | £28.38 (16 unused days out of 31; each line rounded to a penny) |

The app displays request JSON, response JSON, HTTP status, latency and request ID. Switch operations using the navigation. Load example resets the relevant form.

## Automated testing

| Layer | Command | Scope |
|---|---|---|
| Python unit + HTTP integration | `python -m unittest discover -s tests -v` | Business rules, pricing, refunds, all four endpoints, error codes (33 tests, stdlib only) |
| Python coverage (90% gate) | `coverage run --source=cats -m unittest discover -s tests && coverage report --fail-under=90` | Statement coverage of `cats/` |
| Browser end-to-end | `npm ci && npx playwright install && npm run test:e2e` | 27 tests × Chromium, Firefox, WebKit: Evaluate, Get Charges, Get Available Catalogue, Refund, API connectivity, invalid combinations, business rules, error handling, responsive layouts. Asserts real API responses and amounts. |
| Accessibility | `npm run test:a11y` | axe-core WCAG 2.2 A/AA rules on every operation and response state, plus keyboard, focus, labels, live-region and reflow checks. JSON reports are written to `reports/accessibility/`. |
| Post-deployment smoke | `SMOKE_URL=https://catalogue-services.vercel.app npm run test:smoke` | Health, page load, Evaluate and Refund amounts, error handling on the live site |

Playwright starts the app itself with `python -m cats.server` and waits for `/health` before running (see `playwright.config.js`). To run against a server you already started, leave it running on port 8000; locally it is reused.

HTML reports: `npx playwright show-report reports/playwright-html`. Coverage HTML: `coverage html -d reports/html`.

## Architecture overview

```
Browser (static/ HTML+CSS+JS)  ──fetch──▶  cats.server (ThreadingHTTPServer, stdlib)
                                              │  routing, validation, security headers, request IDs
                                              ▼
                              cats/api/*  →  cats/services/*  →  cats/validators/*
                                                       │
                                                       ▼
                                   cats/repositories (in-memory catalogue.json)
```

The same handler serves the local server, the Docker image and the Vercel serverless function (`api/index.py`). There are no third-party runtime dependencies; Node packages are used only for test tooling.

## CI/CD pipeline

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs on every push and pull request:

```
tests ─┬─▶ docker ───────┐
       ├─▶ e2e (×3) ─────┼─▶ deploy (master only) ─▶ smoke
       └─▶ accessibility ┘                                └▶ report
```

### Quality gates

| Gate | Fails the job when |
|---|---|
| Tests discovered | No Python tests are found (`scripts/ci_summary.py unit`) or Playwright finds none |
| Tests pass | Any Python, browser or accessibility test fails (no retries on PR/branch runs) |
| Coverage | Python statement coverage < 90% |
| Docker | Image build fails, `/health` smoke fails, or the container `HEALTHCHECK` is not `healthy` |
| Accessibility | Any in-scope axe violation, or any keyboard/focus/semantics check fails |
| Deployment | Only runs on `master`, only after all four jobs above pass |
| Smoke | Any post-deployment smoke test against the production URL fails |

### Deployment security

Vercel's Git integration is disabled in `vercel.json` (`git.deploymentEnabled: false`) so GitHub Actions is the single deployment path and no push is deployed twice. The deploy job uses the `production` environment (add required reviewers there for a manual approval gate) and these repository secrets, which are never echoed: `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`. If they are missing, the job is skipped with a warning rather than failing the tests. Details: [docs/CI-CD.md](docs/CI-CD.md).

## Accessibility testing strategy

Automated checks use axe-core through Playwright against WCAG 2.2 Level A and AA rules, across all four operation interfaces and their response states (success, business-rule failure, HTTP 400, API unavailable) and a 320px reflow viewport. They are combined with explicit tests for keyboard operation, visible focus, accessible names, landmarks, a skip link, `aria-pressed`, live-region announcements and error identification.

**Automated tests find only a subset of accessibility problems and do not demonstrate WCAG compliance.** Manual VoiceOver, keyboard, zoom and reflow testing is required: see the checklist and the defect log in [docs/ACCESSIBILITY.md](docs/ACCESSIBILITY.md).

## Evidence

- Latest pipeline runs and job summaries: [GitHub Actions](https://github.com/domwokorach/catalogue-services/actions)
- Downloadable artefacts per run: `CATS-Test-Evidence` (JUnit, coverage XML/JSON/HTML), `CATS-Playwright-<browser>` (HTML report, screenshots, traces, JUnit), `CATS-Accessibility-Reports` (axe JSON), `CATS-Deployment-Validation`
- [Test evidence and requirements traceability matrix](docs/TEST-EVIDENCE.md)
- [Accessibility approach, defect log and manual checklist](docs/ACCESSIBILITY.md)
- [CI/CD delivery documentation](docs/CI-CD.md)

## Container and Kubernetes (optional)

```sh
docker build -t cats-demo:local .
docker run --rm -p 127.0.0.1:8000:8000 cats-demo:local
```

For a local Kubernetes cluster, first make the image available to the cluster (e.g. `kind load docker-image cats-demo:local` for kind). Then, against a confirmed local context:

```sh
kubectl config current-context
kubectl apply -f k8s/demo.yaml
kubectl rollout status deployment/cats-demo
kubectl get pods -l app=cats-demo
kubectl port-forward service/cats-demo 8000:8000
```

Use `kubectl logs -l app=cats-demo` to view structured request logs. Example environment variable change: `kubectl set env deployment/cats-demo LOG_LEVEL=DEBUG`. Clean up with `kubectl delete -f k8s/demo.yaml` (local demo context only). The manifest is a local example, not an AWS or Sky deployment configuration.

## Project structure

```
cats-demo/
  cats/                  Python service and catalogue data
    service.py           Business rules and calculations
    server.py            HTTP routing, validation, logs and static assets
    catalogue.json       Fictional products and offers
  static/                Browser demo (HTML, CSS, JavaScript)
  tests/                 Python unit and HTTP integration tests
  e2e/                   Playwright functional, accessibility and smoke tests
  scripts/ci_summary.py  Builds job summaries from real test output
  docs/                  API contract, lifecycle and delivery tool guidance
  k8s/demo.yaml          Local Kubernetes deployment and service
  .github/workflows/     Example GitHub Actions CI
  Dockerfile             Container image definition
  Jenkinsfile            Example Jenkins test/build pipeline
```

Read [API contract and assumptions](docs/API.md) and [SDLC and delivery workflow](docs/DELIVERY.md) for details. The code deliberately uses a simple in-memory catalogue and local HTTP server so it can be explored without credentials or infrastructure. Production deployment would require an approved framework, authentication, authorisation, external data contracts, observability, resilience and security testing.
# Explore-the-catalogue.
