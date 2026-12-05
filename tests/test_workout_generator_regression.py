from __future__ import annotations

import json
from pathlib import Path

import pytest

from generators.workout_generator import WorkoutGenerator


TYPE_TEMPLATES = {
    "HIIT": (60, 75, 90),
    "VO2max": (180, 180, 88),
    "Sweet Spot": (480, 180, 90),
    "Zone 2": (420, 90, 86),
    "Power": (25, 95, 62),
    "Cadence": (90, 90, 90),
}


@pytest.fixture
def generator() -> WorkoutGenerator:
    return WorkoutGenerator()


@pytest.mark.parametrize("workout_type", TYPE_TEMPLATES)
def test_every_type_has_complete_macro_arc(generator, workout_type):
    work, recovery, cadence = TYPE_TEMPLATES[workout_type]
    workout = generator.generate_from_template(
        {
            "template_version": 5,
            "duration_minutes": 30,
            "work_duration_seconds": work,
            "rest_duration_seconds": recovery,
            "default_cadence_rpm": cadence,
            "source_workout_ids": ["regression-fixture"],
            "source_confidence": 0.9,
        },
        30,
        workout_type,
        250,
        "intermediate",
        difficulty="medium",
        template_id=1,
        strict=True,
    )

    roles = [segment["role"] for segment in workout["intervals"]]
    assert workout["actual_duration_seconds"] == 30 * 60
    assert roles[0] == "warmup"
    assert roles[-1] == "cooldown"
    assert "activation" in roles
    assert workout["validation"]["ok"]
    assert all(segment["duration_seconds"] > 0 for segment in workout["intervals"])
    assert all(
        segment["source"]["template_version"] == 5 for segment in workout["intervals"]
    )


def test_difficulty_changes_load_without_changing_rider_ftp(generator):
    template = {
        "template_version": 5,
        "duration_minutes": 30,
        "work_duration_seconds": 60,
        "rest_duration_seconds": 75,
        "default_cadence_rpm": 90,
    }
    generated = [
        generator.generate_from_template(
            template,
            30,
            "HIIT",
            240,
            "intermediate",
            difficulty=difficulty,
            template_id=1,
            strict=True,
        )
        for difficulty in ("easy", "medium", "hard")
    ]

    assert [workout["ftp"] for workout in generated] == [240, 240, 240]
    loads = [workout["estimated_training_load"] for workout in generated]
    assert loads == sorted(loads)
    assert loads[0] < loads[1] < loads[2]


def test_power_and_sweet_spot_have_distinct_targets_and_cadence(generator):
    common = {
        "template_version": 5,
        "duration_minutes": 30,
        "work_duration_seconds": 60,
        "rest_duration_seconds": 120,
    }
    power = generator.generate_from_template(
        dict(common, default_cadence_rpm=62),
        30,
        "Power",
        250,
        strict=True,
    )
    sweet_spot = generator.generate_from_template(
        dict(common, default_cadence_rpm=90),
        30,
        "Sweet Spot",
        250,
        strict=True,
    )
    power_work = next(item for item in power["intervals"] if item["role"] == "peak")
    sweet_work = next(
        item for item in sweet_spot["intervals"] if item["role"] == "peak"
    )

    assert power_work["target_ftp_percent_min"] > sweet_work["target_ftp_percent_min"]
    assert power_work["cadence_rpm_max"] < sweet_work["cadence_rpm_min"]


def test_cadence_workout_has_deliberate_low_and_high_drills(generator):
    workout = generator.generate_from_template(
        {
            "template_version": 5,
            "duration_minutes": 20,
            "work_duration_seconds": 90,
            "rest_duration_seconds": 90,
        },
        20,
        "Cadence",
        220,
        strict=True,
    )
    roles = {segment["role"] for segment in workout["intervals"]}
    assert {"cadence_low", "cadence_high"}.issubset(roles)


def test_unavailable_exact_template_is_not_silently_scaled(generator):
    with pytest.raises(ValueError, match="No exact template"):
        generator.generate(60, "HIIT", 220, strict=True)


def test_workout_shapes_match_golden_fixtures(generator):
    fixture_path = Path(__file__).parent / "fixtures" / "golden_workout_shapes.json"
    expected = json.loads(fixture_path.read_text(encoding="utf-8"))

    for workout_type, shape in expected.items():
        work, recovery, cadence = TYPE_TEMPLATES[workout_type]
        generated = generator.generate_from_template(
            {
                "template_version": 5,
                "duration_minutes": 30,
                "work_duration_seconds": work,
                "rest_duration_seconds": recovery,
                "default_cadence_rpm": cadence,
            },
            30,
            workout_type,
            250,
            strict=True,
        )
        assert generated["actual_duration_seconds"] == shape["duration_seconds"]
        assert [item["role"] for item in generated["intervals"]] == shape["roles"]
