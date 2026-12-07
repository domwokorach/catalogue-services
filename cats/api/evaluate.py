from ..services import evaluate_service
from ..validators.eligibility_validator import parse_customer
from ..validators.product_validator import parse_basket


def evaluate(data):
    customer = parse_customer(data)
    products, offers = parse_basket(data)
    return evaluate_service.evaluate(customer, products, offers)
