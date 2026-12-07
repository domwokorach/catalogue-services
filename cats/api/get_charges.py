from ..services import charges_service
from ..validators.product_validator import parse_basket


def get_charges(data):
    products, offers = parse_basket(data)
    return charges_service.get_charges(products, offers)
