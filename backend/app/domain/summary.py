from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from app.domain.period import MINIMUM_RESPONDENTS
from app.domain.scoring import round_tenth


class AverageStatus(StrEnum):
    available = "available"
    insufficient_responses = "insufficient_responses"
    no_eligible_employees = "no_eligible_employees"


@dataclass(frozen=True)
class Summary:
    eligible_count: int
    respondent_count: int
    participation_percent: Decimal | None
    average_score: Decimal | None
    average_status: AverageStatus


def summarize(*, eligible_count: int, scores: list[Decimal]) -> Summary:
    """Apply the reporting privacy rules to scores already selected for the scope.

    Counts stay visible below the threshold. The average does not. A scope with
    nobody eligible cannot show a participation rate.
    """
    if eligible_count < 0:
        raise ValueError("eligible_count cannot be negative")
    if eligible_count == 0:
        return Summary(
            eligible_count=0,
            respondent_count=0,
            participation_percent=None,
            average_score=None,
            average_status=AverageStatus.no_eligible_employees,
        )

    respondent_count = len(scores)
    participation_percent = round_tenth(
        Decimal(respondent_count) * Decimal(100) / Decimal(eligible_count)
    )
    if respondent_count < MINIMUM_RESPONDENTS:
        return Summary(
            eligible_count=eligible_count,
            respondent_count=respondent_count,
            participation_percent=participation_percent,
            average_score=None,
            average_status=AverageStatus.insufficient_responses,
        )

    average_score = round_tenth(sum(scores, Decimal(0)) / Decimal(respondent_count))
    return Summary(
        eligible_count=eligible_count,
        respondent_count=respondent_count,
        participation_percent=participation_percent,
        average_score=average_score,
        average_status=AverageStatus.available,
    )
