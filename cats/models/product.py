from typing import Optional, TypedDict


class Product(TypedDict):
    id: str
    name: str
    monthly_pence: int
    segments: list
    group: Optional[str]
    requires: list
