"""Vercel Python entry point: serves the CATS API with the same handler as the local server."""
from http.server import BaseHTTPRequestHandler
from cats.server import Handler


class handler(Handler, BaseHTTPRequestHandler):  # Vercel looks up a top-level `handler`
    pass
