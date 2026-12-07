# CI/CD delivery

Single workflow: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml).

| # | Job | Runs on | Needs | Key checks |
|---|---|---|---|---|
| 1 | Build, Test and Coverage | all pushes/PRs | – | compileall, unittest via JUnit runner, coverage (XML, JSON, HTML), tests-discovered check, `--fail-under=90` |
| 2 | Docker Build Validation | all | 1 | image build, `/health` smoke, container `HEALTHCHECK` = healthy |
| 3 | End-to-End Browser Testing | all | 1 | Playwright matrix: chromium, firefox, webkit (no retries) |
| 4 | Accessibility Testing | all | 1 | axe-core + keyboard/ARIA checks; zero violations allowed |
| 5 | Deployment to Vercel | push/dispatch on `master` | 1–4 | `vercel pull/build/deploy --prebuilt --prod` |
| 6 | Post-deployment Smoke Testing | after 5 | 5 | health + Playwright smoke against the production URL |
| – | Pipeline Status | always | all | roll-up summary; fails if any job failed |

Pull requests and non-`master` branches run jobs 1–4 only.

## Evidence produced

Each job writes a summary (commit SHA, UTC timestamp, counts, gate status) computed by `scripts/ci_summary.py` from the real output files, and uploads artefacts for 30 days:

| Artefact | Contents |
|---|---|
| `CATS-Test-Evidence` | `test-results.txt`, `junit/*.xml`, `coverage.txt/xml/json`, `html/` coverage report |
| `CATS-Playwright-<browser>` | HTML report, JUnit XML, JSON results, failure screenshots and traces |
| `CATS-Accessibility-Reports` | `accessibility/*.json` per scenario, `summary.json`, Playwright report |
| `CATS-Deployment-Validation` | `deployment-validation.json`, smoke results |

## Deployment setup (one-off)

1. In the Vercel project, run `vercel link` locally and read `.vercel/project.json` for `orgId` and `projectId`. Create a Vercel access token (Account Settings → Tokens), scoped to the team.
2. GitHub → Settings → Secrets and variables → Actions → add secrets `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`. Optionally set repository variable `PRODUCTION_URL` if the production domain differs from `https://catalogue-services.vercel.app`.
3. GitHub → Settings → Environments → `production`: restrict deployment branches to `master` and optionally add required reviewers.
4. Vercel's native Git deployments are turned off by `git.deploymentEnabled: false` in `vercel.json`, so each commit is deployed exactly once, by this pipeline, after the gates pass. Preview deployments for PRs are therefore not created; remove that setting if you prefer Vercel previews (production would then deploy twice, so keep production disabled via the Vercel project's Git settings instead).

Secrets are only exposed to the deploy step as environment variables; GitHub masks them in logs. The CLI is pinned (`vercel@68.7.0`).

## Local reproduction

```sh
python -m pip install -r requirements-dev.txt
coverage run --source=cats -m xmlrunner discover -s tests -o reports/junit && coverage report --fail-under=90
npm ci && npx playwright install && npx playwright test
```
