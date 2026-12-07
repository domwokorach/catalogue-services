from ..models.charge import ChargeLine, Charges
from ..repositories.catalogue_repository import OFFERS, PRODUCTS
from ..validators.offer_validator import pricing_issues


def calculate_charges(products, offers):
    discount = {OFFERS[oid]['product_id']: OFFERS[oid]['discount_pence'] for oid in offers}
    lines = []
    for pid in products:
        p = PRODUCTS[pid]
        saving = min(p['monthly_pence'], discount.get(pid, 0))
        lines.append(ChargeLine(pid, p['name'], p['monthly_pence'], saving, p['monthly_pence'] - saving))
    return Charges(lines).to_dict()


def get_charges(products, offers):
    errors = pricing_issues(products, offers)
    return {'priceable': not errors, 'reasons': errors,
            'charges': calculate_charges(products, offers) if not errors else None,
            'eligibility_checked': False}
