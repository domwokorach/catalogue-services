from ..services import catalogue_service
from ..validators.eligibility_validator import parse_customer


def get_available_catalogue(data):
    return catalogue_service.get_available_catalogue(parse_customer(data))
