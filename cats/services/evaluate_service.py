from ..validators.eligibility_validator import eligibility
from .charges_service import calculate_charges


def evaluate(customer, products, offers):
    errors = eligibility(customer, products, offers)
    return {'valid': not errors, 'reasons': errors,
            'charges': calculate_charges(products, offers) if not errors else None}
