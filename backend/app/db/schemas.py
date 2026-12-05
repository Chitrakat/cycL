"""Pydantic schemas for API request/response validation."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class WorkoutSegment(BaseModel):
    """Canonical generated workout segment."""

    role: str
    zone: str | None = None
    block_id: str | None = None
    repetition: int | None = Field(None, gt=0)
    duration_seconds: int = Field(..., gt=0)
    rpe: float | None = Field(None, ge=0, le=10)
    training_zone: str | None = None
    target_ftp_percent_min: float | None = None
    target_ftp_percent_max: float | None = None
    target_watts_min: int | None = Field(None, ge=0)
    target_watts_max: int | None = Field(None, ge=0)
    cadence_rpm_min: float | None = Field(None, ge=40, le=140)
    cadence_rpm_max: float | None = Field(None, ge=40, le=140)
    cadence_rpm: float | None = None
    power_level: str | None = None
    intensity_level: float | None = None
    power_watts: int | None = Field(None, ge=0)
    recovery_after_seconds: int | None = Field(None, gt=0)
    source: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def normalize_legacy_segment(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        normalized = dict(value)
        normalized.setdefault(
            "role",
            normalized.get("zone") or normalized.get("description") or "unknown",
        )
        normalized.setdefault("duration_seconds", normalized.get("duration"))
        cadence = normalized.get("cadence_rpm") or normalized.get("cadence")
        if cadence not in (None, 0):
            normalized.setdefault("cadence_rpm_min", cadence)
            normalized.setdefault("cadence_rpm_max", cadence)
        return normalized

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "role": "main_set",
                "block_id": "hiit-1",
                "repetition": 1,
                "duration_seconds": 60,
                "rpe": 8,
                "training_zone": "VO2max",
                "target_ftp_percent_min": 105,
                "target_ftp_percent_max": 115,
                "target_watts_min": 252,
                "target_watts_max": 276,
                "cadence_rpm_min": 90,
                "cadence_rpm_max": 100,
            }
        }
    )


class PowerByZone(BaseModel):
    """Power levels by zone type."""

    warmup: float | None = None
    main_set: float | None = None
    recovery: float | None = None
    cooldown: float | None = None


class ScalingFactors(BaseModel):
    """Workout scaling configuration."""

    hiit: dict[str, Any] | None = None
    zone2: dict[str, Any] | None = None
    sweetspot: dict[str, Any] | None = None
    vo2max: dict[str, Any] | None = None
    power: dict[str, Any] | None = None
    cadence: dict[str, Any] | None = None


class WorkoutTemplateCreate(BaseModel):
    """Request schema for creating a workout template."""

    workout_type: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    duration_minutes: int = Field(..., gt=0)
    ftp_percentage: float = Field(..., gt=0, le=100)
    power_profile: list[float] = Field(..., min_length=1)
    power_by_zone: dict[str, float | None] = Field(...)
    structure: list[dict[str, Any]] = Field(..., min_length=1)
    scaling_factors: dict[str, Any] | None = None

    @field_validator("workout_type")
    @classmethod
    def validate_workout_type(cls, v: str) -> str:
        """Validate workout type format."""
        if not v.replace("_", "").isalnum():
            raise ValueError("Workout type must contain only alphanumeric characters and underscores")
        return v.lower()

    @field_validator("ftp_percentage")
    @classmethod
    def validate_ftp_percentage(cls, v: float) -> float:
        """Validate FTP percentage."""
        if not (0 < v <= 100):
            raise ValueError("FTP percentage must be between 0 and 100")
        return v


class WorkoutTemplateResponse(WorkoutTemplateCreate):
    """Response schema for workout templates."""

    id: int
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GeneratedWorkoutCreate(BaseModel):
    """Request schema for generating a personalized workout."""

    template_id: int = Field(..., gt=0)
    duration_minutes: int = Field(..., description="Requested duration in minutes")
    ftp: int = Field(..., gt=0, le=500)  # User's FTP in watts
    fitness_level: str = Field("intermediate", pattern="^(beginner|intermediate|advanced)$")
    scaling_type: str | None = Field(
        None, pattern="^(easy|medium|hard)$", description="Requested workout difficulty"
    )
    user_id: str | None = None

    @field_validator("ftp")
    @classmethod
    def validate_ftp(cls, v: int) -> int:
        """Validate FTP value."""
        if not (50 <= v <= 500):
            raise ValueError("FTP must be between 50 and 500 watts")
        return v

    @field_validator("duration_minutes")
    @classmethod
    def validate_duration_minutes(cls, v: int) -> int:
        """Allow only standardized workout durations."""
        allowed = {20, 30, 40, 60}
        if v not in allowed:
            raise ValueError("Duration must be one of: 20, 30, 40, 60 minutes")
        return v


class GeneratedWorkoutResponse(BaseModel):
    """Response schema for generated workouts."""

    id: int
    user_id: str | None
    template_id: int
    template_version: int | None = None
    generation_version: str | None = None
    schema_version: int | None = None
    workout_type: str
    duration_minutes: int
    ftp: int
    fitness_level: str
    scaling_type: str | None
    power_profile: list[float]
    segments: list[WorkoutSegment]
    workout_metadata: dict[str, Any] | None
    created_at: datetime
    generated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WorkoutEventCreate(BaseModel):
    """Structured workout lifecycle or feedback event."""

    event_type: Literal[
        "pause", "resume", "skip", "complete", "abandon", "feedback"
    ]
    elapsed_seconds: int = Field(..., ge=0)
    details: dict[str, Any] = Field(default_factory=dict)


class TemplateListResponse(BaseModel):
    """Response for listing templates."""

    total: int
    templates: list[WorkoutTemplateResponse]


class WorkoutListResponse(BaseModel):
    """Response for listing generated workouts."""

    total: int
    limit: int
    offset: int
    workouts: list[GeneratedWorkoutResponse]
