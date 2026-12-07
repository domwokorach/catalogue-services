"""Vercel Python entry point: serves the CATS API with the same handler as the local server."""
from cats.server import Handler as handler  # noqa: F401  (Vercel looks up `handler`)
