from datetime import date, datetime
from zoneinfo import ZoneInfo

UTC = ZoneInfo("UTC")

# The exercise asks for one fixed reporting month rather than a selector.
REPORTING_MONTH = date(2026, 11, 1)
MINIMUM_RESPONDENTS = 5

_MONTHS = (
    "",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def reporting_window(month: date = REPORTING_MONTH) -> tuple[datetime, datetime]:
    """Return the half-open UTC interval [start, end) for the reporting month."""
    start = datetime(month.year, month.month, 1, tzinfo=UTC)
    if month.month == 12:
        end = datetime(month.year + 1, 1, 1, tzinfo=UTC)
    else:
        end = datetime(month.year, month.month + 1, 1, tzinfo=UTC)
    return start, end


def reporting_month_key(month: date = REPORTING_MONTH) -> str:
    return f"{month.year:04d}-{month.month:02d}"


def reporting_month_label(month: date = REPORTING_MONTH) -> str:
    return f"{_MONTHS[month.month]} {month.year}"
