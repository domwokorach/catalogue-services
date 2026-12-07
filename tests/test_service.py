import unittest
from cats.api import evaluate, get_charges, get_available_catalogue, refund
from cats.exceptions.catalogue_exceptions import RequestError


def basket(products, offers=(), segment='new', active=()):
    return {'customer': {'segment': segment, 'active_products': list(active)},
            'products': list(products), 'offers': list(offers)}


class CatalogueTests(unittest.TestCase):
    def test_valid_discounted_basket(self):
        result = evaluate(basket(['TV_BASIC','BROADBAND'], ['WELCOME10','FIBRE5']))
        self.assertTrue(result['valid'])
        self.assertEqual(result['charges']['total_monthly_pence'], 4000)
        self.assertEqual(result['charges']['discount_pence'], 1500)

    def test_conflicting_packages(self):
        result = evaluate(basket(['TV_BASIC','TV_PREMIUM']))
        self.assertFalse(result['valid'])
        self.assertIsNone(result['charges'])
        self.assertIn('PRODUCT_CONFLICT', [r['code'] for r in result['reasons']])

    def test_prerequisite(self):
        self.assertFalse(evaluate(basket(['SPORTS']))['valid'])
        self.assertTrue(evaluate(basket(['TV_BASIC','SPORTS']))['valid'])
        self.assertTrue(evaluate(basket(['SPORTS'],segment='existing',active=['TV_BASIC']))['valid'])

    def test_segment_and_offer(self):
        self.assertFalse(evaluate(basket(['MOBILE']))['valid'])
        self.assertFalse(evaluate(basket(['TV_BASIC'], ['WELCOME10'],segment='existing'))['valid'])

    def test_owned_product(self):
        self.assertFalse(evaluate(basket(['TV_BASIC'],segment='existing',active=['TV_BASIC']))['valid'])

    def test_get_charges_bypasses_eligibility(self):
        data = {'products':['TV_BASIC','TV_PREMIUM','MOBILE'],'offers':['WELCOME10']}
        result = get_charges(data)
        self.assertTrue(result['priceable'])
        self.assertFalse(result['eligibility_checked'])
        self.assertEqual(result['charges']['total_monthly_pence'],7000)

    def test_missing_offer_target(self):
        data = basket(['TV_PREMIUM'], ['WELCOME10'])
        self.assertFalse(evaluate(data)['valid'])
        self.assertFalse(get_charges(data)['priceable'])

    def test_malformed_inputs(self):
        for data in [basket(['X']),basket(['TV_BASIC','TV_BASIC']),{'products':'TV_BASIC'}, {'customer':{'segment':'other'}}]:
            with self.subTest(data=data), self.assertRaises(RequestError): evaluate(data)

    def test_gac_new_and_existing(self):
        new = get_available_catalogue(basket([]))
        self.assertNotIn('MOBILE', [p['id'] for p in new['products']])
        sports = next(p for p in new['products'] if p['id']=='SPORTS')
        self.assertTrue(sports['requires_additional_purchase'])
        self.assertEqual(len(sports['eligible_baskets']), 2)
        existing = get_available_catalogue(basket([],segment='existing',active=['TV_BASIC']))
        self.assertEqual({p['id'] for p in existing['products']}, {'BROADBAND','SPORTS','CINEMA','MOBILE'})
        self.assertEqual({o['id'] for o in existing['offers']},{'FIBRE5','LOYALSPORT'})
        self.assertFalse(next(p for p in existing['products'] if p['id']=='SPORTS')['requires_additional_purchase'])

    def test_every_advertised_gac_basket_evaluates_valid(self):
        for segment, active in [('new',[]),('existing',[]),('existing',['TV_PREMIUM']),('existing',['TV_BASIC','BROADBAND'])]:
            available = get_available_catalogue(basket([],segment=segment,active=active))
            for p in available['products']:
                for b in p['eligible_baskets']:
                    self.assertTrue(evaluate(basket(b,segment=segment,active=active))['valid'])
                    for o in available['offers']:
                        if o['product_id']==p['id']:
                            self.assertTrue(evaluate(basket(b,[o['id']],segment,active))['valid'])


class RefundTests(unittest.TestCase):
    def data(self, cancel='2026-12-16', paid=2500, start='2026-12-01', end='2027-01-01'):
        return {'cancellation_date':cancel,'items':[{'product_id':'TV_BASIC','period_start':start,'end_date':end,'paid_pence':paid}]}

    def test_partial_refund(self):
        result = refund(self.data())
        self.assertEqual(result['lines'][0]['unused_days'],16)
        self.assertEqual(result['total_refund_pence'],1290)

    def test_full_and_zero(self):
        self.assertEqual(refund(self.data('2026-11-30'))['total_refund_pence'],2500)
        self.assertEqual(refund(self.data('2027-01-01'))['total_refund_pence'],0)
        self.assertEqual(refund(self.data('2027-02-01'))['total_refund_pence'],0)

    def test_round_half_up(self):
        self.assertEqual(refund(self.data('2026-12-02',1,'2026-12-01','2026-12-03'))['total_refund_pence'],1)

    def test_leap_year(self):
        self.assertEqual(refund(self.data('2028-02-29',2900,'2028-02-01','2028-03-01'))['total_refund_pence'],100)

    def test_invalid_refund(self):
        for data in [self.data(paid=-1),self.data(paid=True),self.data(end='2026-12-01'),self.data('2026-02-30'),{'cancellation_date':'2026-12-01','items':[]}]:
            with self.subTest(data=data), self.assertRaises(RequestError):refund(data)
