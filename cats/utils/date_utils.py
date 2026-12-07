from datetime import date

from ..exceptions.catalogue_exceptions import RequestError


def parse_date(value, field):
    try:
        if not isinstance(value, str) or len(value) != 10:
            raise ValueError
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError
        return parsed
    except (ValueError, TypeError):
        raise RequestError(f'{field} must be YYYY-MM-DD') from None
