
"""Generate structured practice interview reports."""

# Absolute imports

from notebooks.module_practice.text_utils import (
    count_words,
    get_unique_words
)

from notebooks.module_practice.score_utils import (
    calculate_average,
    classify_performance
)


def generate_report(
    candidate_name: str,
    answer: str,
    topic_scores: dict[str, float]
) -> dict:
    """Combine text statistics and interview scores."""

    candidate_name = candidate_name.strip()

    if not candidate_name:

        raise ValueError(
            "Candidate name is required."
        )

    average = calculate_average(
        list(topic_scores.values())
    )

    weak_topics = [
        topic
        for topic, score in topic_scores.items()
        if score < 70
    ]

    return {
        "candidate_name": candidate_name,
        "word_count": count_words(answer),
        "unique_word_count": len(
            get_unique_words(answer)
        ),
        "topic_scores": topic_scores.copy(),
        "average_score": round(average, 2),
        "performance": classify_performance(average),
        "weak_topics": weak_topics
    }
