from __future__ import annotations

import math
import re
from typing import Any, Mapping

UNKNOWN_WORKOUT_TYPE = "Unknown/Needs Review"


def classify_workout_type(
    title: str,
    description: str,
    keywords: Mapping[str, list[str]],
    priority: list[str],
) -> str:
    """Return the classified type, preserving the original scalar-returning API."""
    return classify_workout_type_details(
        title, description, keywords, priority
    )["workout_type"]


def classify_workout_type_with_confidence(
    title: str,
    description: str,
    keywords: Mapping[str, list[str]],
    priority: list[str],
) -> dict[str, Any]:
    """Compatibility alias for callers that need classification metadata."""
    return classify_workout_type_details(title, description, keywords, priority)


def classify_workout_type_details(
    title: str,
    description: str,
    keywords: Mapping[str, list[str]],
    priority: list[str],
) -> dict[str, Any]:
    """Score title and description matches, with title evidence weighted first."""
    title_lower = title.lower()
    description_lower = description.lower()
    scores: dict[str, float] = {}
    evidence: dict[str, list[str]] = {}

    for workout_type in _ordered_types(keywords, priority):
        score = 0.0
        matched: list[str] = []
        for keyword in keywords.get(workout_type, []):
            normalized = keyword.strip().lower()
            if not normalized:
                continue
            title_count = _phrase_count(title_lower, normalized)
            description_count = _phrase_count(description_lower, normalized)
            if not title_count and not description_count:
                continue

            # More specific phrases carry more weight; description repetition is
            # supporting evidence and cannot routinely override the title.
            words = len(normalized.split())
            title_weight = (
                4.5
                + min(words, 3) * 2.5
                + min(len(normalized), 12) / 20
            )
            description_weight = 0.8 + min(words, 3) * 0.2
            score += title_count * title_weight
            if description_count:
                score += description_weight + min(description_count - 1, 3) * 0.1
            matched.append(keyword)

        scores[workout_type] = score
        evidence[workout_type] = matched

    ranked = sorted(
        scores,
        key=lambda workout_type: (
            -scores[workout_type],
            _priority_index(workout_type, priority),
        ),
    )
    best_score = scores[ranked[0]] if ranked else 0.0
    if best_score <= 0:
        return {
            "workout_type": UNKNOWN_WORKOUT_TYPE,
            "classification_confidence": 0.0,
            "matched_keywords": [],
            "alternate_types": [],
        }

    second_score = scores[ranked[1]] if len(ranked) > 1 else 0.0
    # Confidence reflects both evidence strength and separation from a rival.
    strength = 1.0 - math.exp(-best_score / 7.5)
    separation = 1.0 if not second_score else (best_score - second_score) / best_score
    confidence = max(0.0, min(1.0, strength * (0.6 + 0.4 * separation)))
    workout_type = ranked[0]
    if confidence < 0.35 or best_score < 1.5:
        workout_type = UNKNOWN_WORKOUT_TYPE

    return {
        "workout_type": workout_type,
        "classification_confidence": round(confidence, 4),
        "matched_keywords": evidence[ranked[0]],
        "alternate_types": [
            {"workout_type": candidate, "score": round(scores[candidate], 3)}
            for candidate in ranked[1:4]
            if scores[candidate] > 0
        ],
    }


def _ordered_types(
    keywords: Mapping[str, list[str]], priority: list[str]
) -> list[str]:
    return list(
        dict.fromkeys(
            list(priority)
            + [workout_type for workout_type in keywords if workout_type not in priority]
        )
    )


def _priority_index(workout_type: str, priority: list[str]) -> int:
    try:
        return priority.index(workout_type)
    except ValueError:
        return len(priority)


def _phrase_count(text: str, phrase: str) -> int:
    return len(re.findall(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text))
