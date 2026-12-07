# Test evidence and requirements traceability

Automated evidence for CATS is produced by the [CATS CI Pipeline](../.github/workflows/ci.yml) on every push and pull request. Each run publishes the test log and coverage summary to the workflow summary page, and uploads the `CATS-Test-Evidence` artifact (test log, `coverage.txt`, `coverage.xml`, HTML coverage report; retained 30 days).

Reproduce locally:

```sh
coverage run --source=cats -m unittest discover -s tests -v
coverage report
```

## Requirements traceability matrix

Requirement IDs are illustrative demo identifiers, not an official Sky numbering scheme. Results are from the CI run on 2026-12-07 (Python 3.13 test suite, 20 tests, all passing); the CI run history is the authoritative record.

| Req ID | Business requirement | Test scenario | Expected result | Automated test(s) | Result |
|---|---|---|---|---|---|
| CATS-001 | Evaluate | Valid product combination | Accepted | `test_service.CatalogueTests.test_valid_discounted_basket`, `test_prerequisite`, `test_http.HttpTests.test_all_four_endpoints` (evaluate) | Pass |
| CATS-002 | Evaluate | Conflicting products | Rejected with `PRODUCT_CONFLICT` | `test_service.CatalogueTests.test_conflicting_packages`, `test_segment_and_offer`, `test_owned_product` | Pass |
| CATS-003 | Get Charges | Apply eligible discounts | Correct charges | `test_service.CatalogueTests.test_valid_discounted_basket` (total 4000p, discount 1500p), `test_get_charges_bypasses_eligibility`, `test_http.HttpTests.test_all_four_endpoints` (get-charges) | Pass |
| CATS-004 | Get Available Catalogue (GAC) | Existing customer eligibility | Eligible products and offers returned | `test_service.CatalogueTests.test_gac_new_and_existing`, `test_every_advertised_gac_basket_evaluates_valid`, `test_http.HttpTests.test_all_four_endpoints` (get-available-catalogue) | Pass |
| CATS-005 | Refund | Mid-contract cancellation | Correct prorated refund (1290p for 16 unused days of 31) | `test_service.RefundTests.test_partial_refund`, `test_full_and_zero`, `test_round_half_up`, `test_leap_year`, `test_http.HttpTests.test_all_four_endpoints` (refund) | Pass |
| CATS-006 | API validation | Invalid request | Appropriate HTTP error (400, 405, 413, 415, 404) | `test_http.HttpTests.test_business_rejection_and_http_errors`, `test_service.CatalogueTests.test_malformed_inputs`, `test_service.RefundTests.test_invalid_refund` | Pass |
| CATS-007 | Service availability | Health endpoint | HTTP 200 with `X-Request-ID` | `test_http.HttpTests.test_health_and_catalogue`, `test_concurrent_health_smoke`; plus the CI `docker` job curls `/health` on the built container | Pass |

## Latest local execution

```
Ran 20 tests in 0.540s

OK
```

Statement coverage of `cats/`: **87%** (334 statements, 45 missed, from CI run 47890535529). CI now enforces a 90% minimum (`coverage report --fail-under=90`); the latest local run (33 tests) measures 99%, so refresh this figure from the next CI run.
