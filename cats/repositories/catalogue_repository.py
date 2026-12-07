"""Read-only access to the master catalogue."""
import json

from ..config.settings import CATALOGUE_PATH

CATALOGUE = json.loads(CATALOGUE_PATH.read_text())
PRODUCTS = {p['id']: p for p in CATALOGUE['products']}
OFFERS = {o['id']: o for o in CATALOGUE['offers']}
