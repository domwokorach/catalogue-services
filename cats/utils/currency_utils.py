"""All money is integer pence."""
CURRENCY = 'GBP'


def round_half_up_div(numerator, denominator):
    """Exact round-half-up for non-negative rational amounts, no floats."""
    return (2 * numerator + denominator) // (2 * denominator)
