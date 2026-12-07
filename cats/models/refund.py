from dataclasses import asdict, dataclass
from datetime import date

from ..utils.currency_utils import CURRENCY


@dataclass(frozen=True)
class RefundItem:
    product_id: str
    period_start: date
    end_date: date
    paid_pence: int


@dataclass(frozen=True)
class RefundLine:
    product_id: str
    period_days: int
    unused_days: int
    paid_pence: int
    refund_pence: int


@dataclass(frozen=True)
class Refund:
    cancellation_date: date
    lines: list

    def to_dict(self):
        return {'currency': CURRENCY, 'cancellation_date': self.cancellation_date.isoformat(),
                'lines': [asdict(l) for l in self.lines],
                'total_refund_pence': sum(l.refund_pence for l in self.lines)}
