# Delivery lifecycle and engineering tools

This is a suggested workflow based on the CATS team description, not an official Sky process or connected workspace.

| Phase | Roles and responsibilities | Example artefact |
|---|---|---|
| Analysis | Technical Analyst gathers and analyses stakeholder requirements; developers help scope feasibility and technologies. | Jira story, acceptance criteria |
| Design | Technical Analyst facilitates refinement and checks alignment to requirements; developers propose and challenge solutions. | API contract, decision record in Confluence |
| Development | Developers implement code and unit tests, review changes and ensure alignment to design. | Git branch, pull request, `cats/service.py` |
| Testing | QA creates relevant E2E/non-functional tests; developers clarify expected behaviour. Integration with other Sky services is handled via the team's Jenkins pipeline. | `tests/`, test evidence and pipeline results |
| Deployment | Jenkins and Core Platform DevOps Engineers automate the real deployment; developers monitor rollout. | Example `Jenkinsfile`, local K8s manifest, deployment checks |
| Maintenance | Customers/stakeholders raise requests or issues; Technical Analyst gathers requirements; developers design and implement fixes; testers verify. | Incident or feature ticket, regression test |

## Tool mapping

| Tool | Application to this project |
|---|---|
| Jira | Track backlog, acceptance criteria, defects and work in progress. Example ticket below. |
| Git/GitHub | Version code, use a branch per ticket, pull requests and peer review. Example GitHub CI is included. |
| PyCharm/IntelliJ | Open the extracted folder, choose interpreter, run and debug the Python module and tests. |
| Jenkins | Example declarative pipeline checks out code, runs tests and optionally builds a Docker image. Requires a configured agent; it does not deploy or contact Sky services. |
| Confluence | Store API contracts, decisions, test evidence and runbooks. Markdown documentation here can be adapted into pages. |
| Slack/Teams | Communicate questions, reviews, build failures and incidents. No webhooks or integrations configured. |
| Logging/alerting | The service emits JSON request logs; a real platform can aggregate and alert on error rates/latency. No alert thresholds or vendor configuration assumed. |
| Kubernetes | Local sample deployment includes probes, environment variables and resource limits. Use your approved cluster tooling for real deployments. |
| AWS | Real CATS workloads deploy to AWS via platform-managed infrastructure. No AWS credentials, cloud resources or direct deployment in this demo. |

## Example Jira story (fictional)

**CATS-101 — Validate product and offer combinations**

As a catalogue consumer, I want to check a requested product and offer basket against a customer's active products and segment, so that incompatible purchases are rejected before checkout.

Acceptance criteria:
- Given a new customer and eligible TV product with welcome offer, Evaluate returns valid and the discounted price.
- Given two mutually exclusive TV products, Evaluate returns invalid and a `PRODUCT_CONFLICT` reason.
- Given Sports without an active or requested TV product, Evaluate returns `MISSING_PREREQUISITE`.
- Given an existing customer using a new-customer-only offer, Evaluate returns `OFFER_INELIGIBLE`.
- Given malformed or unknown product IDs, the API returns HTTP 400.
- Unit and HTTP integration tests pass, and API documentation describes the rules.

## Git workflow example

From the extracted project directory:

```sh
git init
git add .
git commit -m "Initial CATS demo"
git switch -c feature/CATS-101-eligibility
```

A remote GitHub repository is not created by this archive. After changes, run tests, commit, push to a configured remote and open a PR referencing the Jira ticket. Have a developer review, QA verify the agreed scenarios and follow the team's approved merge policy.

## Monitoring and deployment checklist

- Before merge: peer review, automated test pass, review changed API contract and confirm acceptance criteria.
- Before deployment: approved target environment, successful image build, platform configuration and integration verification.
- During rollout: check rollout status, readiness, pod restarts, service errors and latency.
- After rollout: execute synthetic Evaluate/GAC/Refund smoke tests against fictional data; compare to expected results; report issues through the approved incident process.
- Real-world extensions: contract tests against downstream services, performance/load tests, resilience and security testing, approved alert routing and rollback process.

None of the cloud, Jira, GitHub remote, Jenkins, Confluence or messaging integrations has been provisioned or executed. The included files are local examples and templates.
