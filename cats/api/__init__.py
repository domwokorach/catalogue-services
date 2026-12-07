from .evaluate import evaluate
from .get_available_catalogue import get_available_catalogue
from .get_charges import get_charges
from .refund import refund

ROUTES = {'/api/v1/evaluate': evaluate, '/api/v1/get-charges': get_charges,
          '/api/v1/get-available-catalogue': get_available_catalogue, '/api/v1/refund': refund}
