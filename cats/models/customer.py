from dataclasses import dataclass


@dataclass(frozen=True)
class Customer:
    segment: str
    active_products: list
