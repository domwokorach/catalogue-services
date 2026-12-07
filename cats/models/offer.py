from typing import TypedDict


class Offer(TypedDict):
    id: str
    name: str
    product_id: str
    discount_pence: int
    segments: list
