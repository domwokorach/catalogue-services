from ..exceptions.catalogue_exceptions import RequestError
from ..models.customer import Customer
from ..repositories.catalogue_repository import OFFERS, PRODUCTS
from .offer_validator import issue, pricing_issues
from .product_validator import id_list


def parse_customer(data):
    c = data.get('customer')
    if not isinstance(c, dict) or c.get('segment') not in ('new', 'existing'):
        raise RequestError('customer.segment must be new or existing')
    active = id_list(c, 'active_products', PRODUCTS)
    if c['segment'] == 'new' and active:
        raise RequestError('New customers cannot have active products in this demo')
    return Customer(c['segment'], active)


def eligibility(customer, products, offers):
    segment, active = customer.segment, customer.active_products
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
