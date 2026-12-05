from __future__ import annotations

from typing import Any

from generators.planner import plan_workout


def scale_hiit(
    template: dict[str, Any], target_duration: int, workout_type: str = "HIIT"
) -> dict[str, Any]:
    return plan_workout(template, target_duration, workout_type)


def scale_zone2(
    template: dict[str, Any], target_duration: int, workout_type: str = "Zone 2"
) -> dict[str, Any]:
    return plan_workout(template, target_duration, workout_type)


def scale_sweetspot(
    template: dict[str, Any], target_duration: int, workout_type: str = "Sweet Spot"
) -> dict[str, Any]:
    return plan_workout(template, target_duration, workout_type)


def scale_vo2max(
    template: dict[str, Any], target_duration: int, workout_type: str = "VO2max"
) -> dict[str, Any]:
    return plan_workout(template, target_duration, workout_type)


def scale_power(
    template: dict[str, Any], target_duration: int, workout_type: str = "Power"
) -> dict[str, Any]:
    return plan_workout(template, target_duration, workout_type)


def scale_cadence(
    template: dict[str, Any], target_duration: int, workout_type: str = "Cadence"
) -> dict[str, Any]:
    return plan_workout(template, target_duration, workout_type)
