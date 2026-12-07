from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent.parent
CATALOGUE_PATH = PACKAGE_DIR / 'data' / 'catalogue.json'
STATIC_DIR = PACKAGE_DIR.parent / 'static'
MAX_BODY_BYTES = 65536
SOCKET_TIMEOUT_SECONDS = 10
