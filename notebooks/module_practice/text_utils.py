
"""Reusable text processing utilities."""


def normalize_text(text: str) -> str:
    """Remove extra whitespace and normalize case."""

    return " ".join(text.casefold().split())


def count_words(text: str) -> int:
    """Return the number of words in the text."""

    return len(text.split())


def get_unique_words(text: str) -> set[str]:
    """Return unique normalized words."""

    return set(normalize_text(text).split())


if __name__ == "__main__":

    sample = "  Python   supports Classes  "

    print(normalize_text(sample))

    print(count_words(sample))

    print(sorted(get_unique_words(sample)))
