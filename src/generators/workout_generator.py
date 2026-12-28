from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from generators.personalizer import personalize
from generators.planner import (
    GENERATION_VERSION,
    HARD_DURATION_POLICIES,
    HARD_TYPE_POLICIES,
    SUPPORTED_TYPES,
    plan_workout,
)
from generators.template_manager import get_template
from generators.validator import validate_generated, validate_template


class WorkoutGenerator:
    def __init__(self, template_path: str | None = None) -> None:
        self._template_path = template_path

    def generate(
        self,
        duration: int,
        workout_type: str,
        fitness_level: str = "intermediate",
        strict: bool = True,
        difficulty: str | None = None,
    ) -> dict[str, Any]:
        template = get_template(
            workout_type,
            duration,
            path=self._template_path or "data/templates/workout_templates.json",
        )
        if not template:
            raise ValueError(f"No template for {workout_type} and {duration} minutes")
        if template.get("extrapolated_from_minutes") is not None:
            raise ValueError(
                f"No exact template for {workout_type} and {duration} minutes; "
                f"closest is {template['extrapolated_from_minutes']} minutes"
            )

        return self.generate_from_template(
            template=template,
            duration=duration,
            workout_type=workout_type,
            fitness_level=fitness_level,
            difficulty=difficulty,
            strict=strict,
        )

    def generate_from_template(
        self,
        template: dict[str, Any],
        duration: int,
        workout_type: str,
        fitness_level: str = "intermediate",
        template_id: int | None = None,
        strict: bool = True,
        difficulty: str | None = None,
    ) -> dict[str, Any]:
        if workout_type not in SUPPORTED_TYPES:
            raise ValueError(f"No planner for {workout_type}")
        if fitness_level not in {"beginner", "intermediate", "advanced"}:
            raise ValueError(f"Unsupported fitness level: {fitness_level}")

        template_validation = validate_template(template)
        if not template_validation["ok"]:
            reason = ", ".join(template_validation.get("failures", [])[:3])
            raise ValueError(
                f"Workout template failed validation: {reason or 'invalid template'}"
            )

        planner_level = _planner_level(fitness_level, difficulty)
        planned = plan_workout(template, duration, workout_type, planner_level)
        if planner_level == "advanced":
            medium = plan_workout(template, duration, workout_type, "intermediate")
            _validate_hard_ordering(
                workout_type,
                duration,
                medium["difficulty_metrics"],
                planned["difficulty_metrics"],
            )
        intervals = personalize(planned["intervals"])
        template_version = int(template.get("template_version", template.get("version", 1)))
        source_ids = template.get("source_workout_ids", [])
        source_confidence = template.get("source_confidence", 0.85)
        for interval in intervals:
            interval.setdefault("source", {})
            interval["source"].update(
                {
                    "template_id": template_id,
                    "template_version": template_version,
                    "source_workout_ids": source_ids,
                    "confidence": source_confidence,
                    "parser_version": template.get("parser_version"),
                }
            )

        actual_seconds = sum(int(item["duration_seconds"]) for item in intervals)
        estimated_load = _estimate_training_load(intervals)
        generated_at = datetime.now(timezone.utc)
        workout: dict[str, Any] = {
            "workout_id": str(uuid4()),
            "template_id": template_id,
            "template_version": template_version,
            "generation_version": GENERATION_VERSION,
            "schema_version": 5,
            "video_id": f"generated-{generated_at:%Y%m%d%H%M%S}",
            "title": f"Generated {workout_type} {duration}min",
            "url": "",
            "workout_type": workout_type,
            "duration_minutes": duration,
            "target_duration_seconds": duration * 60,
            "actual_duration_seconds": actual_seconds,
            "estimated_training_load": estimated_load,
            "difficulty_metrics": planned["difficulty_metrics"],
            "fitness_level": fitness_level,
            "difficulty": difficulty or _difficulty_name(fitness_level),
            "generated_at": generated_at.isoformat(),
            "intervals": intervals,
        }

        validation = validate_generated(workout, duration, workout_type)
        workout["validation"] = validation
        if strict and not validation["ok"]:
            reason = ", ".join(validation.get("reasons", [])[:3]) or "validation failed"
            raise ValueError(f"Workout generation failed validation: {reason}")
        return workout


def _estimate_training_load(intervals: list[dict[str, Any]]) -> float:
    weighted = sum(
        (
            (
                float(interval.get("target_intensity_percent_min", 0))
                + float(interval.get("target_intensity_percent_max", 0))
            )
            / 200
        )
        ** 2
        * int(interval.get("duration_seconds", 0))
        for interval in intervals
    )
    duration = sum(int(interval.get("duration_seconds", 0)) for interval in intervals)
    if not duration or weighted <= 0:
        return 0.0
    intensity_factor = (weighted / duration) ** 0.5
    return round((duration / 3600) * intensity_factor**2 * 100, 1)


def _planner_level(fitness_level: str, difficulty: str | None) -> str:
    if difficulty is None:
        return fitness_level
    levels = {"easy": "beginner", "medium": "intermediate", "hard": "advanced"}
    if difficulty not in levels:
        raise ValueError(f"Unsupported difficulty: {difficulty}")
    return levels[difficulty]


def _difficulty_name(fitness_level: str) -> str:
    return {
        "beginner": "easy",
        "intermediate": "medium",
        "advanced": "hard",
    }[fitness_level]


def _validate_hard_ordering(
    workout_type: str,
    duration: int,
    medium: dict[str, Any],
    hard: dict[str, Any],
) -> None:
    failures = []
    if (
        hard["total_high_intensity_seconds"]
        <= medium["total_high_intensity_seconds"]
    ):
        failures.append("hard high-intensity minutes do not exceed medium")
    if hard["peak_rpe"] <= medium["peak_rpe"]:
        failures.append("hard peak RPE does not exceed medium")
    if (
        hard["recovery_seconds_per_work_second"]
        > medium["recovery_seconds_per_work_second"]
    ):
        failures.append("hard recovery/work exceeds medium")
    recovery_floor = float(
        HARD_TYPE_POLICIES[workout_type]["recovery_ratio_floor"]
    )
    if hard["recovery_seconds_per_work_second"] < recovery_floor:
        failures.append("hard recovery/work falls below its reviewed floor")
    expected_high_intensity_seconds = int(
        HARD_DURATION_POLICIES[duration]["high_intensity_minutes"][workout_type]
        * 60
    )
    if (
        hard["total_high_intensity_seconds"]
        != expected_high_intensity_seconds
    ):
        failures.append("hard high-intensity exposure misses its duration cap")
    if failures:
        raise ValueError(
            f"Hard {workout_type} {duration}-minute policy failed ordering: "
            + "; ".join(failures)
        )
