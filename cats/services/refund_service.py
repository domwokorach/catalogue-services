from ..models.refund import Refund, RefundLine
from ..utils.currency_utils import round_half_up_div


def calculate_refund(cancellation, items):
    lines = []
    for item in items:
        days = (item.end_date - item.period_start).days
        unused = max(0, (item.end_date - max(cancellation, item.period_start)).days)
        amount = round_half_up_div(item.paid_pence * unused, days)
        lines.append(RefundLine(item.product_id, days, unused, item.paid_pence, amount))
    return Refund(cancellation, lines).to_dict()
