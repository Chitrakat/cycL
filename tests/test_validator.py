from __future__ import annotations

from generators.validator import validate_generated
from generators.workout_generator import WorkoutGenerator


TEMPLATE = {
    "duration_minutes": 20,
    "template_version": 5,
    "interval_count": 6,
    "work_duration_seconds": 60,
    "rest_duration_seconds": 60,
    "default_power_level": "7/10",
    "default_cadence_rpm": 90,
    "source_workout_ids": ["fixture"],
    "source_confidence": 0.9,
}


def _valid_workout():
    return WorkoutGenerator().generate_from_template(
        TEMPLATE, 20, "HIIT", 250, "intermediate", strict=False
    )


def test_validate_generated_accepts_complete_arc():
    workout = _valid_workout()
    result = validate_generated(workout, target_duration=20, workout_type="HIIT")
    assert result["ok"]
    assert result["duration_delta_seconds"] == 0
    assert result["structure_valid"]


def test_validate_generated_rejects_non_positive_duration():
    workout = _valid_workout()
    workout["intervals"][4]["duration_seconds"] = 0
    result = validate_generated(workout, target_duration=20, workout_type="HIIT")
    assert not result["ok"]
    assert any("non-positive duration" in reason for reason in result["failures"])


def test_validate_generated_rejects_missing_structure():
    workout = _valid_workout()
    workout["intervals"] = workout["intervals"][3:-1]
    result = validate_generated(workout, target_duration=14, workout_type="HIIT")
    assert not result["ok"]
    assert "missing warmup" in result["failures"]
    assert "missing cooldown" in result["failures"]
