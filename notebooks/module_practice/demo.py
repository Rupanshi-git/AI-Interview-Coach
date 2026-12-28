
"""Demonstrate modular interview report generation."""

from pprint import pprint

# Relative import

from .report_generator import generate_report


def main():

    candidate_name = "Alex"

    answer = (
        "Python supports classes and objects. "
        "Python also supports inheritance."
    )

    topic_scores = {
        "Python": 90,
        "Machine Learning": 80,
        "NLP": 85,
        "SQL": 65
    }

    report = generate_report(
        candidate_name,
        answer,
        topic_scores
    )

    print("----- Interview Report -----")

    pprint(report, sort_dicts=False)


if __name__ == "__main__":

    main()
