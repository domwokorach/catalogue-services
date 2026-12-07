import json
import logging

LOG = logging.getLogger('cats')


def log_request(request_id, method, route, status, duration_ms):
    """Structured request log; never log bodies or customer data."""
    LOG.info(json.dumps({'request_id': request_id, 'method': method, 'route': route,
                         'status': status, 'duration_ms': duration_ms}))
