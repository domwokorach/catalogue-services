from ..exceptions.catalogue_exceptions import RequestError
from ..models.refund import RefundItem
from ..repositories.catalogue_repository import PRODUCTS
from ..services import refund_service
from ..utils.date_utils import parse_date


def parse_items(items):
    if not isinstance(items, list) or not items:
        raise RequestError('items must be a non-empty list')
    parsed, seen = [], set()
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
        if (end - start).days <= 0:
            raise RequestError('end_date must be after period_start')
        parsed.append(RefundItem(pid, start, end, paid))
    return parsed


def refund(data):
    cancellation = parse_date(data.get('cancellation_date'), 'cancellation_date')
    return refund_service.calculate_refund(cancellation, parse_items(data.get('items')))
