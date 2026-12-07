import json
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from cats.server import Handler


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.thread.join()

    def request(self, path, data=None, content_type='application/json'):
        body = json.dumps(data).encode() if data is not None else None
        req = Request(self.base+path, data=body, headers={'Content-Type':content_type})
        try:
            res = urlopen(req,timeout=5)
        except HTTPError as exc:
            res = exc
        with res:
            return res.status, json.loads(res.read()), res.headers

    def test_demo_assets(self):
        for path in ['/','/style.css','/app.js']:
            with urlopen(self.base+path, timeout=5) as res:
                self.assertEqual(res.status,200)
                self.assertTrue(res.read())

    def test_health_and_catalogue(self):
        for path in ['/health','/ready','/api/v1/catalogue']:
            status, data, headers = self.request(path)
            self.assertEqual(status,200)
            self.assertTrue(headers['X-Request-ID'])

    def test_all_four_endpoints(self):
        basket = {'customer':{'segment':'new'},'products':['TV_BASIC'],'offers':['WELCOME10']}
        cases = [('evaluate',basket,'valid',True),('get-charges',basket,'priceable',True),
                 ('get-available-catalogue',basket,'currency','GBP'),
                 ('refund',{'cancellation_date':'2026-12-16','items':[{'product_id':'TV_BASIC','period_start':'2026-12-01','end_date':'2027-01-01','paid_pence':2500}]},'total_refund_pence',1290)]
        for endpoint, payload, key, expected in cases:
            with self.subTest(endpoint=endpoint):
                status,data,_ = self.request('/api/v1/'+endpoint,payload)
                self.assertEqual(status,200); self.assertEqual(data[key],expected)

    def test_business_rejection_and_http_errors(self):
        self.assertEqual(self.request('/api/v1/evaluate',{'customer':{'segment':'new'},'products':['SPORTS']})[:2][0],200)
        self.assertEqual(self.request('/api/v1/evaluate',{})[0],400)
        self.assertEqual(self.request('/api/v1/evaluate',{},'text/plain')[0],415)
        self.assertEqual(self.request('/api/v1/evaluate')[0],405)
        self.assertEqual(self.request('/missing')[0],404)
        self.assertEqual(self.request('/api/v1/evaluate',{'data':'x'*66000})[0],413)

    def test_concurrent_health_smoke(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            results=list(pool.map(lambda _:self.request('/health'),range(12)))
        self.assertTrue(all(r[0]==200 for r in results))
        self.assertEqual(len({r[2]['X-Request-ID'] for r in results}),12)
