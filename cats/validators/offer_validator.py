from ..repositories.catalogue_repository import OFFERS


def issue(code, message, item=None):
    return {'code': code, 'message': message, **({'item': item} if item else {})}


def pricing_issues(products, offers):
    errors, targets = [], set()
    for oid in offers:
        target = OFFERS[oid]['product_id']
        if target not in products:
            errors.append(issue('OFFER_TARGET_MISSING', f'{oid} requires {target} in the requested basket.', oid))
        if target in targets:
            errors.append(issue('OFFER_STACKING', f'Only one offer per product is supported: {target}.', oid))
        targets.add(target)
    return errors
