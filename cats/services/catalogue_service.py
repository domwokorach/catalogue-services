from ..models.customer import Customer
from ..repositories.catalogue_repository import OFFERS, PRODUCTS
from ..utils.currency_utils import CURRENCY
from ..validators.eligibility_validator import eligibility


def get_available_catalogue(customer):
    segment, active = customer.segment, customer.active_products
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
        valid_baskets = [b for b in candidates if not eligibility(Customer(segment, active), b, [])]
        if valid_baskets:
            available.append({**p, 'eligible_baskets': valid_baskets,
                              'requires_additional_purchase': all(len(b) > 1 for b in valid_baskets)})
    offers = [o for o in OFFERS.values() if segment in o['segments'] and
              any(p['id'] == o['product_id'] for p in available)]
    return {'currency': CURRENCY, 'products': available, 'offers': offers}
