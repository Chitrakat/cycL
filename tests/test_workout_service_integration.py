from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.db.database import Base  # noqa: E402
from app.db.models import GeneratedWorkout, WorkoutTemplate  # noqa: E402
from app.services.workout_service import WorkoutService  # noqa: E402


def _db() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return Session(bind=engine)


def _template(session: Session) -> WorkoutTemplate:
    template = WorkoutTemplate(
        workout_type="HIIT",
        name="Regression HIIT",
        duration_minutes=30,
        ftp_percentage=1.0,
        power_profile=["7/10"],
        power_by_zone={},
        structure=[],
        scaling_factors={
            "interval_count": 6,
            "work_duration_seconds": 60,
            "rest_duration_seconds": 75,
            "warmup_minutes": 5,
            "cooldown_minutes": 5,
            "default_power_level": "7/10",
            "default_cadence_rpm": 90,
            "cadence_by_zone": {},
            "blocks": [],
            "source_workout_ids": ["fixture"],
            "source_confidence": 0.9,
            "schema_version": 5,
            "template_version": 5,
        },
        version=5,
    )
    session.add(template)
    session.commit()
    session.refresh(template)
    return template


def test_service_persists_valid_versioned_workout_once():
    session = _db()
    template = _template(session)

    result = WorkoutService(session).generate_workout(
        duration_minutes=30,
        template_id=template.id,
        fitness_level="intermediate",
        scaling_type="hard",
    )

    assert "ftp" not in result
    assert result["template_id"] == template.id
    assert result["template_version"] == 5
    assert result["generation_version"] == "2.0.0"
    assert result["workout_metadata"]["template_version"] == 5
    assert result["workout_metadata"]["generation_version"] == "2.0.0"
    assert result["workout_metadata"]["difficulty"] == "hard"
    assert result["workout_metadata"]["validation"]["ok"]
    assert sum(segment["duration_seconds"] for segment in result["segments"]) == 1800
    assert all(segment["duration_seconds"] > 0 for segment in result["segments"])
    assert all(
        segment["duration_seconds"] % 5 == 0 for segment in result["segments"]
    )
    assert session.query(GeneratedWorkout).count() == 1

    event = WorkoutService(session).record_workout_event(
        result["id"], "feedback", 1800, {"difficulty_rating": "right"}
    )
    stored = session.get(GeneratedWorkout, result["id"])
    assert event["event_type"] == "feedback"
    assert stored.workout_metadata["feedback"] == {"difficulty_rating": "right"}
    assert stored.workout_metadata["events"][0]["elapsed_seconds"] == 1800


def test_service_rejects_duration_mismatch_without_persistence():
    session = _db()
    template = _template(session)

    try:
        WorkoutService(session).generate_workout(
            duration_minutes=20,
            template_id=template.id,
        )
    except ValueError as error:
        assert "not 20 minutes" in str(error)
    else:
        raise AssertionError("duration mismatch was accepted")

    assert session.query(GeneratedWorkout).count() == 0


def test_service_reads_legacy_generated_segment_schema():
    session = _db()
    template = _template(session)
    legacy = GeneratedWorkout(
        user_id="legacy-user",
        template_id=template.id,
        workout_type="HIIT",
        duration_minutes=1,
        ftp=200,
        fitness_level="intermediate",
        scaling_type=None,
        power_profile=[0.7],
        segments=[
            {
                "zone": "main set",
                "duration": 60,
                "power_level": "7/10",
                "cadence": 90,
            }
        ],
        workout_metadata={
            "validation": {"ok": True},
            "template_version": 3,
            "generation_version": "legacy",
        },
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        generated_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    session.add(legacy)
    session.commit()
    session.refresh(legacy)

    response = WorkoutService(session).get_workout_by_id(legacy.id)

    assert response.segments[0].role == "main set"
    assert response.segments[0].duration_seconds == 60
    assert response.segments[0].cadence_rpm_min == 90
    assert response.template_version == 3


def test_service_rejects_stale_template_versions():
    session = _db()
    template = _template(session)
    template.version = 4
    session.commit()

    try:
        WorkoutService(session).generate_workout(
            duration_minutes=30,
            template_id=template.id,
        )
    except ValueError as error:
        assert "No matching template" in str(error)
    else:
        raise AssertionError("stale template version was selected")

    assert session.query(GeneratedWorkout).count() == 0


@pytest.mark.parametrize(
    ("field", "duration"),
    [
        ("work_duration_seconds", 0),
        ("rest_duration_seconds", -5),
    ],
)
def test_service_rejects_non_positive_template_segments_without_persistence(
    field, duration
):
    session = _db()
    template = _template(session)
    scaling = dict(template.scaling_factors)
    scaling[field] = duration
    template.scaling_factors = scaling
    session.commit()

    with pytest.raises(ValueError, match="non-positive duration"):
        WorkoutService(session).generate_workout(
            duration_minutes=30,
            template_id=template.id,
        )

    assert session.query(GeneratedWorkout).count() == 0


def test_service_rejects_template_zero_second_recovery_without_persistence():
    session = _db()
    template = _template(session)
    scaling = dict(template.scaling_factors)
    scaling["blocks"] = [
        {"role": "warmup", "duration_seconds": 300},
        {
            "role": "main_set",
            "work_duration_seconds": 60,
            "recovery_duration_seconds": 0,
        },
        {"role": "cooldown", "duration_seconds": 300},
    ]
    template.scaling_factors = scaling
    session.commit()

    with pytest.raises(ValueError, match="recovery_duration_seconds.*non-positive"):
        WorkoutService(session).generate_workout(
            duration_minutes=30,
            template_id=template.id,
        )

    assert session.query(GeneratedWorkout).count() == 0


@pytest.mark.parametrize("duration", [0, -5])
def test_service_rejects_non_positive_generated_segments_without_persistence(
    monkeypatch, duration
):
    session = _db()
    template = _template(session)
    service = WorkoutService(session)
    generate_valid = service.generator.generate_from_template

    def generate_invalid(**kwargs):
        generated = generate_valid(**kwargs)
        generated["intervals"][0]["duration_seconds"] = duration
        return generated

    monkeypatch.setattr(
        service.generator, "generate_from_template", generate_invalid
    )

    with pytest.raises(ValueError, match="Non-positive duration"):
        service.generate_workout(
            duration_minutes=30,
            template_id=template.id,
        )

    assert session.query(GeneratedWorkout).count() == 0


def test_service_rejects_hard_hiit_template_without_warmup():
    session = _db()
    template = _template(session)
    scaling = dict(template.scaling_factors)
    scaling["blocks"] = [
        {"role": "main_set", "duration_seconds": 1200},
        {"role": "cooldown", "duration_seconds": 300},
    ]
    template.scaling_factors = scaling
    session.commit()

    with pytest.raises(ValueError, match="missing warmup"):
        WorkoutService(session).generate_workout(
            duration_minutes=30,
            template_id=template.id,
            scaling_type="hard",
        )

    assert session.query(GeneratedWorkout).count() == 0
