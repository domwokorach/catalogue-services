import http.client
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

from cats import server
from cats.api import evaluate, refund
from cats.exceptions.catalogue_exceptions import RequestError
from cats.models.offer import Offer
from cats.models.product import Product
from cats.utils.date_utils import parse_date
from cats.validators.offer_validator import pricing_issues


class RawHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join()

    def post(self, body=b'', headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            conn.request('POST', '/api/v1/evaluate', body=body,
                         headers={'Content-Type': 'application/json', **(headers or {})})
            res = conn.getresponse()
            return res.status, res.read()
        finally:
            conn.close()

    def test_invalid_content_length(self):
        self.assertEqual(self.post(headers={'Content-Length': 'abc'})[0], 400)

    def test_empty_body(self):
        self.assertEqual(self.post(b'')[0], 400)

    def test_malformed_json(self):
        self.assertEqual(self.post(b'{not json')[0], 400)
        self.assertEqual(self.post(b'\xff\xfe')[0], 400)

    def test_json_body_must_be_object(self):
        self.assertEqual(self.post(b'[1, 2]')[0], 400)

    def test_missing_asset_file_returns_404(self):
        with mock.patch.object(server, 'STATIC_DIR', server.STATIC_DIR / 'nonexistent'):
            conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
            try:
                conn.request('GET', '/app.js')
                self.assertEqual(conn.getresponse().status, 404)
            finally:
                conn.close()

    def test_unhandled_error_returns_500(self):
        with mock.patch.dict(server.ROUTES, {'/api/v1/evaluate': mock.Mock(side_effect=RuntimeError)}):
            self.assertEqual(self.post(b'{}')[0], 500)


class MainTests(unittest.TestCase):
    def test_main_starts_and_stops_on_keyboard_interrupt(self):
        fake = mock.MagicMock()
        fake.__enter__.return_value = fake
        fake.serve_forever.side_effect = KeyboardInterrupt
        with mock.patch.object(server, 'ThreadingHTTPServer', return_value=fake) as cls:
            server.main()
        cls.assert_called_once()
        fake.serve_forever.assert_called_once()


class ValidationTests(unittest.TestCase):
    def test_new_customer_cannot_have_active_products(self):
        with self.assertRaises(RequestError):
            evaluate({'customer': {'segment': 'new', 'active_products': ['TV_BASIC']}, 'products': []})

    def test_id_list_rejects_non_list(self):
        with self.assertRaises(RequestError):
            evaluate({'customer': {'segment': 'new'}, 'products': 'TV_BASIC'})

    def test_offer_stacking_is_reported(self):
        codes = [i['code'] for i in pricing_issues(['TV_BASIC'], ['WELCOME10', 'WELCOME10'])]
        self.assertIn('OFFER_STACKING', codes)

    def test_refund_item_validation(self):
        base = {'cancellation_date': '2026-12-16'}
        for items in ('x', [], ['x'], [{'product_id': 'NOPE'}]):
            with self.subTest(items=items), self.assertRaises(RequestError):
                refund({**base, 'items': items})

    def test_parse_date_rejects_non_canonical(self):
        for value in (20261201, '2026-W01-1', '2026-13-01', None):
            with self.subTest(value=value), self.assertRaises(RequestError):
                parse_date(value, 'd')

    def test_typed_models_are_importable(self):
        self.assertEqual(Offer.__name__, 'Offer')
        self.assertEqual(Product.__name__, 'Product')
