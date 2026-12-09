from decimal import Decimal, ROUND_HALF_UP

TENTH = Decimal("0.1")


def round_tenth(value: Decimal) -> Decimal:
    """Round half away from zero to one decimal place.

    Python's built-in round uses banker's rounding, which would display a
    different score for exact halves.
    """
    return value.quantize(TENTH, rounding=ROUND_HALF_UP)


def format_tenth(value: Decimal) -> str:
    return f"{round_tenth(value):.1f}"


def score_answers(connection: int, support: int, workload: int) -> Decimal:
    """Arithmetic mean of the three answers, multiplied by 10, to one decimal."""
    total = Decimal(connection + support + workload)
    return round_tenth(total * Decimal(10) / Decimal(3))
