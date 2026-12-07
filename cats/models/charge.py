from dataclasses import asdict, dataclass

from ..utils.currency_utils import CURRENCY


@dataclass(frozen=True)
class ChargeLine:
    product_id: str
    name: str
    base_pence: int
    discount_pence: int
    monthly_pence: int


@dataclass(frozen=True)
class Charges:
    lines: list

    def to_dict(self):
        return {'currency': CURRENCY, 'lines': [asdict(l) for l in self.lines],
                'subtotal_pence': sum(l.base_pence for l in self.lines),
                'discount_pence': sum(l.discount_pence for l in self.lines),
                'total_monthly_pence': sum(l.monthly_pence for l in self.lines)}
