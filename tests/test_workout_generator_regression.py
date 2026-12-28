from __future__ import annotations

import json
from pathlib import Path

import pytest

from generators.planner import HARD_TYPE_POLICIES, _reconcile_exactly
from generators.workout_generator import WorkoutGenerator


TYPE_TEMPLATES = {
    "HIIT": (60, 75, 90),
    "VO2max": (180, 180, 88),
    "Sweet Spot": (480, 180, 90),
    "Zone 2": (420, 90, 86),
    "Power": (25, 95, 62),
    "Cadence": (90, 90, 90),
}


def _template(workout_type: str, duration_minutes: int) -> dict[str, object]:
    work, recovery, cadence = TYPE_TEMPLATES[workout_type]
    return {
        "template_version": 5,
        "duration_minutes": duration_minutes,
        "work_duration_seconds": work,
        "rest_duration_seconds": recovery,
        "default_cadence_rpm": cadence,
        "source_workout_ids": ["regression-fixture"],
        "source_confidence": 0.9,
    }


def _contains_forbidden_output_term(value):
    if isinstance(value, dict):
        return any(
            any(token in str(key).lower() for token in ("ftp", "watt"))
            or _contains_forbidden_output_term(child)
            for key, child in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(_contains_forbidden_output_term(child) for child in value)
    return isinstance(value, str) and any(
        token in value.lower() for token in (" ftp", "watt")
    )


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
        segment["duration_seconds"] % 5 == 0
        for segment in workout["intervals"]
    )
    assert all(
        segment["source"]["template_version"] == 5 for segment in workout["intervals"]
    )


def test_difficulty_changes_relative_load_without_rider_profile(generator):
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
            "intermediate",
            difficulty=difficulty,
            template_id=1,
            strict=True,
        )
        for difficulty in ("easy", "medium", "hard")
    ]

    assert all("ftp" not in workout for workout in generated)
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
        strict=True,
    )
    sweet_spot = generator.generate_from_template(
        dict(common, default_cadence_rpm=90),
        30,
        "Sweet Spot",
        strict=True,
    )
    power_work = next(item for item in power["intervals"] if item["role"] == "peak")
    sweet_work = next(
        item for item in sweet_spot["intervals"] if item["role"] == "peak"
    )

    assert power_work["target_intensity_percent_min"] > sweet_work["target_intensity_percent_min"]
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
        strict=True,
    )
    roles = {segment["role"] for segment in workout["intervals"]}
    assert {"cadence_low", "cadence_high"}.issubset(roles)


def test_unavailable_exact_template_is_not_silently_scaled(generator):
    with pytest.raises(ValueError, match="No exact template"):
        generator.generate(60, "HIIT", strict=True)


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
            strict=True,
        )
        assert generated["actual_duration_seconds"] == shape["duration_seconds"]
        assert [item["role"] for item in generated["intervals"]] == shape["roles"]


def test_rounding_handles_multiple_upward_and_downward_values():
    intervals = [
        {"role": "main_set", "duration_seconds": 12},
        {"role": "recovery", "duration_seconds": 13},
        {"role": "main_set", "duration_seconds": 16},
        {"role": "cooldown", "duration_seconds": 29},
    ]

    _reconcile_exactly(intervals, target_seconds=70)

    assert [item["duration_seconds"] for item in intervals] == [10, 15, 15, 30]
    assert sum(item["duration_seconds"] for item in intervals) == 70


@pytest.mark.parametrize("neutral_role", ["warmup", "recovery", "cooldown"])
def test_rounding_reconciles_with_each_available_neutral_block(neutral_role):
    intervals = [
        {
            "role": "main_set",
            "duration_seconds": 13,
            "recovery_after_seconds": 25,
        },
        {"role": neutral_role, "duration_seconds": 25},
    ]

    _reconcile_exactly(intervals, target_seconds=35)

    assert [item["duration_seconds"] for item in intervals] == [15, 20]
    assert sum(item["duration_seconds"] for item in intervals) == 35
    assert all(item["duration_seconds"] > 0 for item in intervals)
    assert all(item["duration_seconds"] % 5 == 0 for item in intervals)


def test_rounding_updates_recovery_metadata_after_reconciliation():
    intervals = [
        {
            "role": "main_set",
            "duration_seconds": 13,
            "recovery_after_seconds": 12,
        },
        {"role": "recovery", "duration_seconds": 12},
        {"role": "cooldown", "duration_seconds": 5},
    ]

    _reconcile_exactly(intervals, target_seconds=40)

    assert intervals[0]["recovery_after_seconds"] == intervals[1]["duration_seconds"]
    assert intervals[1]["duration_seconds"] == 10


def test_rounding_fails_when_no_positive_neutral_reconciliation_exists():
    intervals = [
        {"role": "main_set", "duration_seconds": 10},
        {"role": "peak", "duration_seconds": 20},
        {"role": "cooldown", "duration_seconds": 5},
    ]

    with pytest.raises(ValueError, match="Unable to reconcile 5-second"):
        _reconcile_exactly(intervals, target_seconds=15)


@pytest.mark.parametrize("duration_minutes", [20, 30, 40, 60])
def test_generated_durations_are_rounded_exact_and_valid(
    generator, duration_minutes
):
    workout = generator.generate_from_template(
        {
            "template_version": 5,
            "duration_minutes": duration_minutes,
            "work_duration_seconds": 61,
            "rest_duration_seconds": 73,
            "default_cadence_rpm": 90,
            "source_workout_ids": ["rounding-fixture"],
        },
        duration_minutes,
        "HIIT",
        difficulty="hard",
        strict=True,
    )

    durations = [segment["duration_seconds"] for segment in workout["intervals"]]
    assert sum(durations) == duration_minutes * 60
    assert all(duration > 0 for duration in durations)
    assert all(duration % 5 == 0 for duration in durations)
    assert workout["actual_duration_seconds"] == duration_minutes * 60
    assert workout["validation"]["ok"]
    assert workout["validation"]["structure_valid"]
    assert [segment["role"] for segment in workout["intervals"]][0] == "warmup"
    assert [segment["role"] for segment in workout["intervals"]][-1] == "cooldown"


@pytest.mark.parametrize("workout_type", TYPE_TEMPLATES)
@pytest.mark.parametrize("duration_minutes", [20, 30, 40, 60])
def test_hard_strictly_exceeds_medium_metrics(
    generator, workout_type, duration_minutes
):
    template = _template(workout_type, duration_minutes)
    medium = generator.generate_from_template(
        template,
        duration_minutes,
        workout_type,
        difficulty="medium",
        strict=True,
    )
    hard = generator.generate_from_template(
        template,
        duration_minutes,
        workout_type,
        difficulty="hard",
        strict=True,
    )

    medium_metrics = medium["difficulty_metrics"]
    hard_metrics = hard["difficulty_metrics"]
    assert (
        hard_metrics["total_high_intensity_seconds"]
        > medium_metrics["total_high_intensity_seconds"]
    )
    assert hard_metrics["peak_rpe"] > medium_metrics["peak_rpe"]
    assert (
        hard_metrics["recovery_seconds_per_work_second"]
        <= medium_metrics["recovery_seconds_per_work_second"]
    )
    assert (
        hard_metrics["validation_status"]
        == "hypothesis_pending_post_workout_feedback"
    )


@pytest.mark.parametrize("workout_type", TYPE_TEMPLATES)
def test_hard_high_intensity_minutes_strictly_scale_with_duration(
    generator, workout_type
):
    high_intensity_minutes = []
    for duration_minutes in (20, 30, 40, 60):
        workout = generator.generate_from_template(
            _template(workout_type, duration_minutes),
            duration_minutes,
            workout_type,
            difficulty="hard",
            strict=True,
        )
        high_intensity_minutes.append(
            workout["difficulty_metrics"]["total_high_intensity_minutes"]
        )

    assert all(
        shorter < longer
        for shorter, longer in zip(
            high_intensity_minutes, high_intensity_minutes[1:]
        )
    )


@pytest.mark.parametrize("workout_type", TYPE_TEMPLATES)
def test_long_hard_workout_has_reset_peak_and_decreasing_effort(
    generator, workout_type
):
    workout = generator.generate_from_template(
        _template(workout_type, 40),
        40,
        workout_type,
        difficulty="hard",
        strict=True,
    )
    intervals = workout["intervals"]

    assert intervals[0]["role"] == "warmup"
    assert any(item["role"] == "activation" for item in intervals)
    assert any(item["role"] == "reset" for item in intervals)
    peak_index = max(
        index for index, item in enumerate(intervals) if item["role"] == "peak"
    )
    decreasing = [
        item
        for item in intervals[peak_index + 1 :]
        if item["role"] != "cooldown"
    ]
    assert sum(item["duration_seconds"] for item in decreasing) >= 300
    assert all(
        item["duration_seconds"] >= 30
        for item in intervals
        if item["role"] in {"recovery", "reset"}
    )
    assert (
        workout["difficulty_metrics"]["reset_interval_evidence"]
        == "trainer_review_assumption"
    )
    assert (
        workout["difficulty_metrics"][
            "maximum_high_intensity_seconds_between_resets"
        ]
        == 900
    )


def test_hard_warmup_scales_with_duration_and_is_capped(generator):
    warmup_seconds = []
    for duration_minutes in (20, 30, 40, 60):
        workout = generator.generate_from_template(
            _template("HIIT", duration_minutes),
            duration_minutes,
            "HIIT",
            difficulty="hard",
            strict=True,
        )
        warmup = [
            item
            for item in workout["intervals"]
            if item["role"] in {"warmup", "activation"}
        ]
        warmup_seconds.append(sum(item["duration_seconds"] for item in warmup))
        main_intensity = min(
            item["target_intensity_percent_min"]
            for item in workout["intervals"]
            if item["role"] in {"main_set", "peak"}
        )
        assert any(item["role"] == "activation" for item in warmup)
        assert max(
            item["target_intensity_percent_max"] for item in warmup
        ) < main_intensity

    assert warmup_seconds == [270, 330, 390, 480]
    assert max(warmup_seconds) == 480


@pytest.mark.parametrize("workout_type", TYPE_TEMPLATES)
@pytest.mark.parametrize("duration_minutes", [20, 30, 40, 60])
def test_hard_recovery_respects_reviewed_type_floor(
    generator, workout_type, duration_minutes
):
    workout = generator.generate_from_template(
        _template(workout_type, duration_minutes),
        duration_minutes,
        workout_type,
        difficulty="hard",
        strict=True,
    )
    assert (
        workout["difficulty_metrics"]["recovery_seconds_per_work_second"]
        >= HARD_TYPE_POLICIES[workout_type]["recovery_ratio_floor"]
    )


@pytest.mark.parametrize("workout_type", TYPE_TEMPLATES)
@pytest.mark.parametrize("duration_minutes", [20, 30, 40, 60])
def test_hard_output_is_five_second_exact_and_excludes_forbidden_terms(
    generator, workout_type, duration_minutes
):
    workout = generator.generate_from_template(
        _template(workout_type, duration_minutes),
        duration_minutes,
        workout_type,
        difficulty="hard",
        strict=True,
    )
    durations = [item["duration_seconds"] for item in workout["intervals"]]

    assert sum(durations) == duration_minutes * 60
    assert all(duration > 0 and duration % 5 == 0 for duration in durations)
    assert not _contains_forbidden_output_term(workout)


@pytest.mark.parametrize("difficulty", ["easy", "medium"])
def test_easy_and_medium_interval_shapes_are_unchanged(generator, difficulty):
    workout = generator.generate_from_template(
        _template("HIIT", 30),
        30,
        "HIIT",
        difficulty=difficulty,
        strict=True,
    )
    assert [item["role"] for item in workout["intervals"]] == [
        "warmup",
        "warmup",
        "activation",
        "main_set",
        "recovery",
        "main_set",
        "recovery",
        "main_set",
        "recovery",
        "main_set",
        "recovery",
        "main_set",
        "recovery",
        "main_set",
        "recovery",
        "main_set",
        "recovery",
        "main_set",
        "recovery",
        "main_set",
        "recovery",
        "peak",
        "recovery",
        "cooldown",
    ]
