from ..exceptions.catalogue_exceptions import RequestError
from ..repositories.catalogue_repository import OFFERS, PRODUCTS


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


def parse_basket(data):
    return id_list(data, 'products', PRODUCTS), id_list(data, 'offers', OFFERS)
