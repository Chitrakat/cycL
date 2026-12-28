from __future__ import annotations

import pytest

from generators.validator import validate_generated, validate_template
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
        TEMPLATE, 20, "HIIT", "intermediate", strict=False
    )


def test_validate_generated_accepts_complete_arc():
    workout = _valid_workout()
    result = validate_generated(workout, target_duration=20, workout_type="HIIT")
    assert result["ok"]
    assert result["duration_delta_seconds"] == 0
    assert result["structure_valid"]


@pytest.mark.parametrize("duration_seconds", [0, -5])
def test_validate_generated_rejects_non_positive_duration(duration_seconds):
    workout = _valid_workout()
    workout["intervals"][4]["duration_seconds"] = duration_seconds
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


def test_validate_generated_rejects_unrounded_duration():
    workout = _valid_workout()
    workout["intervals"][0]["duration_seconds"] += 1
    result = validate_generated(workout, target_duration=20, workout_type="HIIT")
    assert not result["ok"]
    assert "segment 1 duration is not a 5-second step" in result["failures"]


def test_validate_generated_rejects_single_flat_hard_warmup():
    workout = _valid_workout()
    warmup = [
        segment
        for segment in workout["intervals"]
        if segment["role"] in {"warmup", "activation"}
    ]
    remaining = [
        segment
        for segment in workout["intervals"]
        if segment["role"] not in {"warmup", "activation"}
    ]
    warmup[0]["duration_seconds"] = sum(
        segment["duration_seconds"] for segment in warmup
    )
    workout["intervals"] = [warmup[0], *remaining]
    workout["difficulty"] = "hard"

    result = validate_generated(workout, target_duration=20, workout_type="HIIT")

    assert not result["ok"]
    assert "hard workout warmup is missing a primer" in result["failures"]


def test_validate_generated_rejects_missing_warmup():
    workout = _valid_workout()
    removed_seconds = sum(
        segment["duration_seconds"]
        for segment in workout["intervals"]
        if segment["role"] in {"warmup", "activation"}
    )
    workout["intervals"] = [
        segment
        for segment in workout["intervals"]
        if segment["role"] not in {"warmup", "activation"}
    ]
    workout["intervals"][-1]["duration_seconds"] += removed_seconds

    result = validate_generated(workout, target_duration=20, workout_type="HIIT")

    assert not result["ok"]
    assert "missing warmup" in result["failures"]


def test_validate_generated_rejects_missing_cooldown():
    workout = _valid_workout()
    cooldown = workout["intervals"][-1]
    workout["intervals"] = workout["intervals"][:-1]
    workout["intervals"][0]["duration_seconds"] += cooldown["duration_seconds"]

    result = validate_generated(workout, target_duration=20, workout_type="HIIT")

    assert not result["ok"]
    assert "missing cooldown" in result["failures"]


@pytest.mark.parametrize(
    ("phase", "failure"),
    [
        ("warmup", "warmup occurs after main set"),
        ("cooldown", "cooldown occurs before main set"),
    ],
)
def test_validate_generated_rejects_malformed_order(phase, failure):
    workout = _valid_workout()
    warmups = [
        segment
        for segment in workout["intervals"]
        if segment["role"] in {"warmup", "activation"}
    ]
    cooldown = workout["intervals"][-1]
    main = [
        segment
        for segment in workout["intervals"]
        if segment["role"] not in {"warmup", "activation", "cooldown"}
    ]
    workout["intervals"] = (
        [*warmups, cooldown, *main]
        if phase == "cooldown"
        else [*main, *warmups, cooldown]
    )

    result = validate_generated(workout, target_duration=20, workout_type="HIIT")

    assert not result["ok"]
    assert failure in result["failures"]
    assert not result["structure_valid"]


@pytest.mark.parametrize(
    ("field", "duration"),
    [
        ("work_duration_seconds", 0),
        ("rest_duration_seconds", -10),
    ],
)
def test_validate_template_rejects_non_positive_durations(field, duration):
    template = dict(TEMPLATE)
    template[field] = duration

    result = validate_template(template)

    assert not result["ok"]
    assert any("non-positive duration" in reason for reason in result["failures"])


def test_validate_template_rejects_zero_second_recovery():
    template = dict(TEMPLATE)
    template["blocks"] = [
        {"role": "warmup", "duration_seconds": 300},
        {
            "role": "main_set",
            "work_duration_seconds": 60,
            "recovery_duration_seconds": 0,
        },
        {"role": "cooldown", "duration_seconds": 300},
    ]

    result = validate_template(template)

    assert not result["ok"]
    assert (
        "template.blocks[1].recovery_duration_seconds has non-positive duration"
        in result["failures"]
    )


def test_hard_hiit_template_without_warmup_fails_validation():
    template = dict(
        TEMPLATE,
        difficulty="hard",
        blocks=[
            {"role": "main_set", "duration_seconds": 600},
            {"role": "cooldown", "duration_seconds": 300},
        ],
    )

    result = validate_template(template)

    assert not result["ok"]
    assert "missing warmup" in result["failures"]
