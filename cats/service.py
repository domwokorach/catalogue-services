"""Pure catalogue business logic. All money is integer pence."""
import json
from datetime import date
from pathlib import Path

CATALOGUE = json.loads(Path(__file__).with_name('catalogue.json').read_text())
PRODUCTS = {p['id']: p for p in CATALOGUE['products']}
OFFERS = {o['id']: o for o in CATALOGUE['offers']}


class RequestError(ValueError):
    """Malformed request (rather than a business eligibility rejection)."""


def id_list(data, field, lookup):
    values = data.get(field, [])
    if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
        raise RequestError(f'{field} must be a list of strings')
    if len(values) != len(set(values)):
        raise RequestError(f'{field} contains duplicates')
    unknown = [v for v in values if v not in lookup]
    if unknown:
        raise RequestError(f'Unknown {field}: {", ".join(unknown)}')
    return values


def customer(data):
    c = data.get('customer')
    if not isinstance(c, dict) or c.get('segment') not in ('new', 'existing'):
        raise RequestError('customer.segment must be new or existing')
    active = id_list(c, 'active_products', PRODUCTS)
    if c['segment'] == 'new' and active:
        raise RequestError('New customers cannot have active products in this demo')
    return c['segment'], active


def basket(data):
    return id_list(data, 'products', PRODUCTS), id_list(data, 'offers', OFFERS)


def issue(code, message, item=None):
    return {'code': code, 'message': message, **({'item': item} if item else {})}


def pricing_issues(products, offers):
    errors, targets = [], set()
    for oid in offers:
        target = OFFERS[oid]['product_id']
        if target not in products:
            errors.append(issue('OFFER_TARGET_MISSING', f'{oid} requires {target} in the requested basket.', oid))
        if target in targets:
            errors.append(issue('OFFER_STACKING', f'Only one offer per product is supported: {target}.', oid))
        targets.add(target)
    return errors


def charges(products, offers):
    discount = {OFFERS[oid]['product_id']: OFFERS[oid]['discount_pence'] for oid in offers}
    lines = []
    for pid in products:
        p = PRODUCTS[pid]
        saving = min(p['monthly_pence'], discount.get(pid, 0))
        lines.append({'product_id': pid, 'name': p['name'], 'base_pence': p['monthly_pence'],
                      'discount_pence': saving, 'monthly_pence': p['monthly_pence'] - saving})
    return {'currency': 'GBP', 'lines': lines,
            'subtotal_pence': sum(l['base_pence'] for l in lines),
            'discount_pence': sum(l['discount_pence'] for l in lines),
            'total_monthly_pence': sum(l['monthly_pence'] for l in lines)}


def eligibility(segment, active, products, offers):
    errors = pricing_issues(products, offers)
    combined = set(active) | set(products)
    for pid in products:
        p = PRODUCTS[pid]
        if pid in active:
            errors.append(issue('ALREADY_OWNED', f'{p["name"]} is already active.', pid))
        if segment not in p['segments']:
            errors.append(issue('SEGMENT_INELIGIBLE', f'{p["name"]} is unavailable to {segment} customers.', pid))
        if any(not combined.intersection(group) for group in p['requires']):
            errors.append(issue('MISSING_PREREQUISITE', f'{p["name"]} requires a compatible base product.', pid))
        if p['group'] and any(other != pid and PRODUCTS[other]['group'] == p['group'] for other in combined):
            errors.append(issue('PRODUCT_CONFLICT', f'{p["name"]} conflicts with another {p["group"]} product.', pid))
    for oid in offers:
        if segment not in OFFERS[oid]['segments']:
            errors.append(issue('OFFER_INELIGIBLE', f'{oid} is unavailable to {segment} customers.', oid))
    return errors


def evaluate(data):
    segment, active = customer(data)
    products, offers = basket(data)
    errors = eligibility(segment, active, products, offers)
    return {'valid': not errors, 'reasons': errors,
            'charges': charges(products, offers) if not errors else None}


def get_charges(data):
    products, offers = basket(data)
    errors = pricing_issues(products, offers)
    return {'priceable': not errors, 'reasons': errors,
            'charges': charges(products, offers) if not errors else None,
            'eligibility_checked': False}


def get_available_catalogue(data):
    segment, active = customer(data)
    available = []
    # For this catalogue, prerequisites are single-level alternatives. Offer availability
    # means an eligible basket exists, not that every returned item combines with every other.
    for pid, p in PRODUCTS.items():
        if pid in active or segment not in p['segments']:
            continue
        candidates = [[pid]]
        for group in p['requires']:
            if not set(active).intersection(group):
                candidates = [base + [dep] for base in candidates for dep in group]
        valid_baskets = [b for b in candidates if not eligibility(segment, active, b, [])]
        if valid_baskets:
            available.append({**p, 'eligible_baskets': valid_baskets,
                              'requires_additional_purchase': all(len(b) > 1 for b in valid_baskets)})
    offers = [o for o in OFFERS.values() if segment in o['segments'] and
              any(p['id'] == o['product_id'] for p in available)]
    return {'currency': 'GBP', 'products': available, 'offers': offers}


def parse_date(value, field):
    try:
        if not isinstance(value, str) or len(value) != 10:
            raise ValueError
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError
        return parsed
    except (ValueError, TypeError):
        raise RequestError(f'{field} must be YYYY-MM-DD') from None


def refund(data):
    cancellation = parse_date(data.get('cancellation_date'), 'cancellation_date')
    items = data.get('items')
    if not isinstance(items, list) or not items:
        raise RequestError('items must be a non-empty list')
    lines, seen = [], set()
    for item in items:
        if not isinstance(item, dict):
            raise RequestError('Each refund item must be an object')
        pid = item.get('product_id')
        if not isinstance(pid, str) or pid not in PRODUCTS:
            raise RequestError('Unknown refund product_id')
        if pid in seen:
            raise RequestError('Duplicate refund product_id')
        seen.add(pid)
        start = parse_date(item.get('period_start'), 'period_start')
        end = parse_date(item.get('end_date'), 'end_date')
        paid = item.get('paid_pence')
        if type(paid) is not int or paid < 0:
            raise RequestError('paid_pence must be a non-negative integer')
        days = (end - start).days
        if days <= 0:
            raise RequestError('end_date must be after period_start')
        unused = max(0, (end - max(cancellation, start)).days)
        # Exact round-half-up for non-negative rational amounts, no floats.
        amount = (2 * paid * unused + days) // (2 * days)
        lines.append({'product_id': pid, 'period_days': days, 'unused_days': unused,
                      'paid_pence': paid, 'refund_pence': amount})
    return {'currency': 'GBP', 'cancellation_date': cancellation.isoformat(), 'lines': lines,
            'total_refund_pence': sum(l['refund_pence'] for l in lines)}
