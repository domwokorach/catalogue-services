# API contract and demo assumptions

Base URL: `http://127.0.0.1:8000`. JSON request bodies use `Content-Type: application/json`. Monetary values are integers in GBP pence. All successful HTTP responses include a server-generated `X-Request-ID`. Eligibility rejection is a normal HTTP 200 business result, separate from malformed input (400). Unknown routes return 404, wrong GET/POST methods on known routes 405, bodies over 64 KiB 413, and unsupported POST content type 415. Unexpected server errors return 500. No persistence or authentication is implemented.

## Evaluate

```json
{
  "customer": {"segment": "new", "active_products": []},
  "products": ["TV_BASIC", "BROADBAND"],
  "offers": ["WELCOME10", "FIBRE5"]
}
```

`customer.segment` is `new` or `existing`; `active_products`, `products`, `offers` default to empty lists when omitted. IDs must be known and unique within each list. A new customer cannot already own a product in this simplified model. Empty baskets are valid and cost zero. Existing products contribute to eligibility, not the new basket's price. Only one TV package may be owned/purchased; add-ons need a compatible TV package; Mobile is existing-customer-only. Offers must target a product in the requested basket and be available to the segment. Only one offer per product is permitted. No upgrades, removals, credit checks or address-based eligibility are modelled.

Response shape: `valid` (boolean), `reasons` (array of objects with `code`, `message`, and optional `item`), `charges` (object or null). Charges include `currency`, `lines` (product ID, name, base, discount and monthly pence), `subtotal_pence`, `discount_pence` and `total_monthly_pence`.

## Get Charges

Same `products` and `offers` fields as Evaluate, without the customer object. Response uses `priceable`, `reasons`, `charges` and `eligibility_checked: false`. Pricing does not validate segment, conflicts, prerequisites or ownership. Unknown or duplicate IDs are malformed requests; missing offer targets or stacking yield `priceable: false` rather than an arbitrary price. Discounts cannot reduce a line below zero. Charges are monthly recurring amounts only: no taxes, setup costs, contract length, promotional expiry or one-off charges are modelled.

## Get Available Catalogue

```json
{"customer":{"segment":"existing","active_products":["TV_BASIC"]}}
```

Returns `currency`, `products` (catalogue attributes plus `eligible_baskets` and `requires_additional_purchase`) and `offers`. GAC returns a product if there is at least one eligible purchase basket containing it. It may return both alternative TV packages to an unserved customer, but that does not mean both can be bought simultaneously. The demo supports single-level alternative dependencies only. Evaluate the final selected combination before purchase.

## Refund

```json
{
  "cancellation_date":"2026-12-16",
  "items":[
    {"product_id":"TV_BASIC","period_start":"2026-12-01","end_date":"2027-01-01","paid_pence":2500}
  ]
}
```

Dates are ISO `YYYY-MM-DD`. `period_start` is inclusive; `end_date` is exclusive (first day not covered by the paid period); `cancellation_date` is first unused day. `paid_pence` is the amount actually paid for the period after discounts, not necessarily the catalogue price. Each item must specify a distinct known product and a positive-length period.

Formula per product: `unused_days = max(0, end_date - max(cancellation_date, period_start))` measured in whole days. `refund = round_half_up(paid_pence × unused_days / period_days)`. Cancellation on or before start returns the full paid amount; cancellation on or after end returns zero. Refunds are rounded per item then summed. Example: 2500 × 16/31 = 1290 pence (£12.90).

Returns `currency`, `cancellation_date`, `lines` (product ID, period days, unused days, paid pence, refund pence), and `total_refund_pence`. No fees, debt offset, payment processing, tax, statutory cancellation or actual Sky refund policy is implemented.

## Architectural boundaries

Browser → HTTP handler → pure business functions → read-only JSON catalogue. All state lives in a request or the loaded master catalogue. The app is stateless between requests and intended for one local demonstration instance. No customer identifiers are needed. Logs record request IDs, route, method, status and duration; do not record customer request bodies. No downstream systems are contacted.
