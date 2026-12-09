from decimal import Decimal

from app.domain.scoring import round_tenth, score_answers
from app.domain.summary import AverageStatus, summarize


def test_score_is_the_mean_times_ten_rounded_half_up() -> None:
    assert score_answers(1, 1, 2) == Decimal("13.3")
    assert score_answers(1, 2, 2) == Decimal("16.7")
    assert score_answers(5, 5, 5) == Decimal("50.0")
    assert score_answers(0, 0, 0) == Decimal("0.0")
    assert score_answers(10, 10, 10) == Decimal("100.0")
    assert round_tenth(Decimal("10.25")) == Decimal("10.3")
    assert round_tenth(Decimal("10.35")) == Decimal("10.4")


def test_average_is_hidden_below_five_respondents() -> None:
    hidden = summarize(eligible_count=4, scores=[Decimal("10.0")] * 4)
    assert hidden.average_status is AverageStatus.insufficient_responses
    assert hidden.average_score is None
    assert hidden.respondent_count == 4
    assert hidden.participation_percent == Decimal("100.0")

    shown = summarize(eligible_count=6, scores=[Decimal("10.0")] * 5)
    assert shown.average_status is AverageStatus.available
    assert shown.average_score == Decimal("10.0")
    assert shown.respondent_count == 5


def test_zero_eligible_employees_has_no_participation_rate() -> None:
    result = summarize(eligible_count=0, scores=[])
    assert result.average_status is AverageStatus.no_eligible_employees
    assert result.participation_percent is None
    assert result.average_score is None
    assert result.respondent_count == 0


def test_reported_average_rounds_half_up() -> None:
    result = summarize(
        eligible_count=5,
        scores=[
            Decimal("10.0"),
            Decimal("10.0"),
            Decimal("10.0"),
            Decimal("10.0"),
            Decimal("10.3"),
        ],
    )
    assert result.average_score == Decimal("10.1")
