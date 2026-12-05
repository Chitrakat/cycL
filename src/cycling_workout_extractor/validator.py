from __future__ import annotations

from typing import Any

from cycling_workout_extractor.classifier import UNKNOWN_WORKOUT_TYPE


def is_probable_workout(
    title: str, description: str, non_workout_keywords: list[str]
) -> bool:
    haystack = f"{title} {description}".lower()
    return not any(keyword.lower() in haystack for keyword in non_workout_keywords)


def validate_workout(record: dict[str, Any]) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    required_fields = ["video_id", "title", "url", "workout_type", "duration_minutes"]

    for field in required_fields:
        if not record.get(field):
            reasons.append(f"missing {field}")

    confidence = record.get("classification_confidence")
    if isinstance(confidence, (int, float)) and not 0 <= confidence <= 1:
        reasons.append("invalid classification confidence")
    if record.get("workout_type") in {"Unknown", UNKNOWN_WORKOUT_TYPE}:
        reasons.append("workout type needs review")

    intervals = record.get("intervals", [])
    if not intervals:
        reasons.append("missing intervals")
    else:
        for idx, interval in enumerate(intervals, start=1):
            if not interval.get("start_time") or not interval.get("end_time"):
                reasons.append(f"interval {idx} missing time bounds")
                break
            duration = interval.get("duration_seconds", 0)
            if isinstance(duration, (int, float)) and duration < 0:
                reasons.append(f"interval {idx} has negative duration")
                break
            cadence = interval.get("cadence_rpm")
            cadence_min = interval.get("cadence_rpm_min")
            cadence_max = interval.get("cadence_rpm_max")
            if cadence == 0:
                reasons.append(f"interval {idx} represents unknown cadence as zero")
                break
            if (
                cadence_min is not None
                and cadence_max is not None
                and cadence_min > cadence_max
            ):
                reasons.append(f"interval {idx} has invalid cadence range")
                break
            rpe = interval.get("rpe")
            if rpe is not None:
                try:
                    if not 0 <= float(rpe) <= 10:
                        reasons.append(f"interval {idx} has invalid rpe")
                        break
                except (TypeError, ValueError):
                    reasons.append(f"interval {idx} has invalid rpe")
                    break

    timeline = record.get("timeline_metadata")
    if isinstance(timeline, dict):
        ratio = timeline.get("coverage_ratio")
        if ratio is not None and not 0 <= ratio <= 1:
            reasons.append("invalid timeline coverage ratio")

    return len(reasons) == 0, reasons
