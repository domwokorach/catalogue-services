"""Local demonstration HTTP API. Not a production web server."""
import json
import logging
import os
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from .api import ROUTES
from .config.settings import MAX_BODY_BYTES, SOCKET_TIMEOUT_SECONDS, STATIC_DIR
from .exceptions.catalogue_exceptions import RequestError
from .repositories.catalogue_repository import CATALOGUE
from .utils.logging_utils import log_request

ASSETS = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
          '/style.css': ('style.css', 'text/css; charset=utf-8'),
          **{f'/fonts/SkyText-{w}.woff2': (f'fonts/SkyText-{w}.woff2', 'font/woff2') for w in ('Regular', 'Medium', 'Bold')}}
LOG = logging.getLogger('cats')


class Handler(BaseHTTPRequestHandler):
    server_version = 'CATS-Demo/1.0'
    def setup(self):
        super().setup()
        self.connection.settimeout(SOCKET_TIMEOUT_SECONDS)

    def log_message(self, *args):
        pass  # structured request logging below; never log bodies or customer data

    def respond(self, status, payload, content_type='application/json; charset=utf-8'):
        body = json.dumps(payload, ensure_ascii=False).encode() if isinstance(payload, dict) else payload
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Request-ID', self.request_id)
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; frame-ancestors 'none'")
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)
        log_request(self.request_id, self.command,
                    self.route if self.route in ROUTES or self.route in ASSETS or self.route in ('/health','/ready','/api/v1/catalogue') else 'unknown',
                    status, round((time.monotonic()-self.started)*1000, 2))

    def dispatch(self):
        self.request_id = str(uuid.uuid4())
        self.started = time.monotonic()
        self.route = urlsplit(self.path).path
        try:
            if self.command == 'GET':
                if self.route in ASSETS:
                    filename, mime = ASSETS[self.route]
                    return self.respond(200, (STATIC_DIR / filename).read_bytes(), mime)
                if self.route in ('/health', '/ready'):
                    return self.respond(200, {'status':'ok'})
                if self.route == '/api/v1/catalogue':
                    return self.respond(200, CATALOGUE)
            elif self.command == 'POST' and self.route in ROUTES:
                if self.headers.get_content_type() != 'application/json':
                    return self.respond(415, {'error':'Content-Type must be application/json'})
                try:
                    length = int(self.headers.get('Content-Length', '0'))
                except ValueError:
                    raise RequestError('Invalid Content-Length') from None
                if length < 1:
                    raise RequestError('A JSON body is required')
                if length > MAX_BODY_BYTES:
                    return self.respond(413, {'error':'Request exceeds 64 KiB'})
                try:
                    data = json.loads(self.rfile.read(length))
                except (ValueError, UnicodeError):
                    raise RequestError('Malformed JSON') from None
                if not isinstance(data, dict):
                    raise RequestError('JSON body must be an object')
                return self.respond(200, ROUTES[self.route](data))
            if self.route in ROUTES or self.route in ASSETS or self.route in ('/health', '/ready', '/api/v1/catalogue'):
                return self.respond(405, {'error':'Method not allowed'})
            return self.respond(404, {'error':'Not found'})
        except RequestError as exc:
            self.respond(400, {'error': str(exc)})
        except FileNotFoundError:
            self.respond(404, {'error':'Not found'})
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception:
            LOG.exception('Unhandled error; request_id=%s', self.request_id)
            self.respond(500, {'error':'Internal server error'})

    do_GET = dispatch
    do_POST = dispatch


def main():
    logging.basicConfig(level=os.getenv('LOG_LEVEL', 'INFO'), format='%(message)s')
    host, port = os.getenv('HOST', '127.0.0.1'), int(os.getenv('PORT', '8000'))
    with ThreadingHTTPServer((host, port), Handler) as server:
        LOG.info('CATS demo listening on http://%s:%s', host, port)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == '__main__':
    main()
