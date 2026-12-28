
"""Reusable interview scoring utilities."""

from math import isfinite


def validate_score(score: float) -> None:
    """Validate a score between 0 and 100."""

    if (
        isinstance(score, bool)
        or not isinstance(score, (int, float))
        or not isfinite(score)
        or not 0 <= score <= 100
    ):

        raise ValueError(
            "Score must be between 0 and 100."
        )


def calculate_average(scores: list[float]) -> float:
    """Calculate the average of valid scores."""

    if not scores:

        raise ValueError(
            "At least one score is required."
        )

    for score in scores:

        validate_score(score)

    return sum(scores) / len(scores)


def classify_performance(score: float) -> str:
    """Classify interview performance."""

    validate_score(score)

    if score >= 90:
        return "Excellent"

    if score >= 80:
        return "Very Good"

    if score >= 70:
        return "Good"

    if score >= 60:
        return "Average"

    return "Needs Improvement"


if __name__ == "__main__":

    average = calculate_average(
        [90, 80, 70]
    )

    print("Average:", average)

    print(classify_performance(average))
