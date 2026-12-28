from __future__ import annotations

import math
from typing import Any


HIGH_INTENSITY_THRESHOLD = 90.0
HARD_RESET_AFTER_SECONDS = 15 * 60
MAIN_ROLES = {"main_set", "peak", "cadence_low", "cadence_high"}
HARD_WARMUP_ROLES = {"warmup", "activation"}
HARD_RECOVERY_FLOORS = {
    "HIIT": 0.40,
    "VO2max": 0.50,
    "Sweet Spot": 0.25,
    "Power": 1.00,
    "Cadence": 0.50,
    "Zone 2": 0.15,
}
TEMPLATE_DURATION_FIELDS = {
    "duration",
    "duration_seconds",
    "duration_minutes",
    "work_duration_seconds",
    "rest_duration_seconds",
    "recovery_duration_seconds",
    "recovery_after_seconds",
    "warmup_minutes",
    "cooldown_minutes",
    "warmup_seconds",
    "cooldown_seconds",
}


def clamp_warmup_intensity(intervals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for interval in intervals:
        if _role(interval) not in {"warmup", "activation"}:
            continue
        minimum = min(float(interval.get("target_intensity_percent_min", 50) or 50), 70)
        maximum = min(float(interval.get("target_intensity_percent_max", minimum + 5) or minimum + 5), 75)
        interval["target_intensity_percent_min"] = max(35.0, minimum)
        interval["target_intensity_percent_max"] = max(interval["target_intensity_percent_min"], maximum)
    return intervals


def validate_generated(
    workout: dict[str, Any], target_duration: int, workout_type: str
) -> dict[str, Any]:
    warnings: list[str] = []
    failures: list[str] = []
    intervals = workout.get("intervals", [])
    target_seconds = target_duration * 60

    if not intervals:
        failures.append("missing intervals")
        return _result(failures, warnings, target_seconds, False, False)

    durations: list[int] = []
    for index, interval in enumerate(intervals, start=1):
        duration = _number(interval.get("duration_seconds"))
        if duration is None:
            failures.append(f"segment {index} has invalid duration")
            durations.append(0)
        elif not duration.is_integer():
            failures.append(f"segment {index} has non-integer duration")
            durations.append(0)
        elif int(duration) <= 0:
            failures.append(f"segment {index} has non-positive duration")
            durations.append(int(duration))
        else:
            durations.append(int(duration))
            if int(duration) % 5 != 0:
                failures.append(f"segment {index} duration is not a 5-second step")

    duration_delta = sum(durations) - target_seconds
    if duration_delta != 0:
        failures.append("duration mismatch")

    roles = [_role(interval) for interval in intervals]
    failures.extend(_ordering_failures(roles))

    cadence_plausible = True
    for index, interval in enumerate(intervals, start=1):
        cadence_minimum = _number(interval.get("cadence_rpm_min"))
        cadence_maximum = _number(interval.get("cadence_rpm_max"))
        if cadence_minimum is not None and cadence_maximum is not None:
            if cadence_minimum > cadence_maximum or not (
                40 <= cadence_minimum <= 140 and 40 <= cadence_maximum <= 140
            ):
                failures.append(f"segment {index} has invalid cadence range")
                cadence_plausible = False
        elif interval.get("cadence_rpm") is not None:
            cadence = _number(interval.get("cadence_rpm"))
            if cadence is not None and not 40 <= cadence <= 140:
                failures.append(f"segment {index} has unrealistic cadence")
                cadence_plausible = False

        intensity_minimum = _number(interval.get("target_intensity_percent_min"))
        intensity_maximum = _number(interval.get("target_intensity_percent_max"))
        if intensity_minimum is not None or intensity_maximum is not None:
            if (
                intensity_minimum is None
                or intensity_maximum is None
                or intensity_minimum > intensity_maximum
                or intensity_minimum < 30
                or intensity_maximum > 180
            ):
                failures.append(f"segment {index} has invalid intensity target range")

    main_intensities = [
        _intensity_midpoint(interval)
        for interval in intervals
        if _role(interval) in {"main_set", "peak", "cadence_low", "cadence_high"}
    ]
    valid_main = [value for value in main_intensities if value is not None]
    valid_warmup = [
        value
        for interval in intervals
        if _role(interval) in {"warmup", "activation"}
        for value in [_intensity_midpoint(interval)]
        if value is not None
    ]
    if valid_main and valid_warmup and max(valid_main) <= max(valid_warmup) + 5:
        failures.append("workout has no meaningful peak")

    recovery_intensity_ok = True
    for interval in intervals:
        if _role(interval) != "recovery":
            continue
        recovery_midpoint = _intensity_midpoint(interval)
        if recovery_midpoint is not None and recovery_midpoint > 65:
            failures.append("recovery intensity too high")
            recovery_intensity_ok = False

    if workout_type in {"HIIT", "VO2max", "Power", "Sweet Spot"}:
        work_seconds = sum(
            _duration_seconds(interval)
            for interval in intervals
            if _role(interval) in {"main_set", "peak"}
        )
        recovery_seconds = sum(
            _duration_seconds(interval)
            for interval in intervals
            if _role(interval) in {"recovery", "reset"}
        )
        threshold = (
            HARD_RECOVERY_FLOORS[workout_type]
            if workout.get("difficulty") == "hard"
            else 0.55
            if workout_type in {"HIIT", "VO2max"}
            else 0.20
        )
        if work_seconds and recovery_seconds / work_seconds < threshold:
            failures.append("insufficient recovery")

    if workout_type == "Power":
        cadence_midpoints = [
            _cadence_midpoint(interval)
            for interval in intervals
            if _role(interval) in {"main_set", "peak"}
        ]
        if any(value is not None and value > 80 for value in cadence_midpoints):
            warnings.append("power work cadence is higher than expected")
    if workout_type == "Cadence":
        work_roles = {
            _role(interval)
            for interval in intervals
            if _role(interval) in {"cadence_low", "cadence_high"}
        }
        if not {"cadence_low", "cadence_high"}.issubset(work_roles):
            failures.append("cadence workout lacks low/high drills")

    if workout.get("difficulty") == "hard":
        failures.extend(
            _hard_policy_failures(workout, intervals, target_duration)
        )

    metadata_failures = []
    if not workout.get("template_version"):
        metadata_failures.append("missing template version")
    if not workout.get("generation_version"):
        metadata_failures.append("missing generation version")
    failures.extend(metadata_failures)

    return _result(
        failures,
        warnings,
        duration_delta,
        recovery_intensity_ok,
        cadence_plausible,
    )


def _result(
    failures: list[str],
    warnings: list[str],
    duration_delta: int,
    recovery_intensity_ok: bool,
    cadence_plausible: bool,
) -> dict[str, Any]:
    unique_failures = list(dict.fromkeys(failures))
    unique_warnings = list(dict.fromkeys(warnings))
    return {
        "ok": not unique_failures,
        "reasons": unique_failures or unique_warnings,
        "warnings": unique_warnings,
        "failures": unique_failures,
        "duration_delta_seconds": duration_delta,
        "recovery_intensity_ok": recovery_intensity_ok,
        "cadence_plausible": cadence_plausible,
        "structure_valid": not any(
            failure in unique_failures
            for failure in (
                "missing warmup",
                "missing cooldown",
                "missing main set",
                "warmup occurs after main set",
                "cooldown occurs before main set",
                "workout has no meaningful peak",
            )
        ),
        "realism_score": max(
            0, 100 - (10 * len(unique_warnings)) - (25 * len(unique_failures))
        ),
    }


def validate_template(template: dict[str, Any]) -> dict[str, Any]:
    failures: list[str] = []
    _validate_template_durations(template, failures, "template")

    for key in ("blocks", "intervals", "structure"):
        value = template.get(key)
        if not isinstance(value, list) or not value:
            continue
        roles = [
            _role(block)
            for block in value
            if isinstance(block, dict)
        ]
        failures.extend(_ordering_failures(roles))

    unique_failures = list(dict.fromkeys(failures))
    return {
        "ok": not unique_failures,
        "failures": unique_failures,
        "reasons": unique_failures,
    }


def _validate_template_durations(
    value: Any, failures: list[str], path: str
) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if key in TEMPLATE_DURATION_FIELDS:
                if (
                    isinstance(child, bool)
                    or not isinstance(child, (int, float))
                    or not float(child).is_integer()
                    or child <= 0
                ):
                    failures.append(f"{child_path} has non-positive duration")
                continue
            if isinstance(child, (dict, list)):
                _validate_template_durations(child, failures, child_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            if isinstance(child, (dict, list)):
                _validate_template_durations(
                    child, failures, f"{path}[{index}]"
                )


def _ordering_failures(roles: list[str]) -> list[str]:
    failures: list[str] = []
    warmup_positions = [
        index for index, role in enumerate(roles) if role == "warmup"
    ]
    main_positions = [
        index for index, role in enumerate(roles) if role in MAIN_ROLES
    ]
    cooldown_positions = [
        index for index, role in enumerate(roles) if role == "cooldown"
    ]

    if not warmup_positions:
        failures.append("missing warmup")
    if not main_positions:
        failures.append("missing main set")
    if not cooldown_positions:
        failures.append("missing cooldown")
    if (
        main_positions
        and warmup_positions
        and max(warmup_positions) >= min(main_positions)
    ):
        failures.append("warmup occurs after main set")
    if (
        main_positions
        and cooldown_positions
        and min(cooldown_positions) <= max(main_positions)
    ):
        failures.append("cooldown occurs before main set")
    return failures


def _hard_policy_failures(
    workout: dict[str, Any],
    intervals: list[dict[str, Any]],
    target_duration: int,
) -> list[str]:
    failures: list[str] = []
    warmup = [
        item for item in intervals if _role(item) in HARD_WARMUP_ROLES
    ]
    if not warmup:
        failures.append("hard workout is missing warmup")
    elif not any(_role(item) == "activation" for item in warmup):
        failures.append("hard workout warmup is missing a primer")
    elif max(
        (_intensity_midpoint(item) or 0.0)
        for item in warmup
    ) >= max(
        (
            _intensity_midpoint(item) or 0.0
            for item in intervals
            if _role(item) in MAIN_ROLES
        ),
        default=0.0,
    ):
        failures.append("hard workout warmup reaches main-set intensity")

    for index, item in enumerate(intervals, start=1):
        if _role(item) in {"recovery", "reset"} and int(
            item.get("duration_seconds", 0) or 0
        ) < 30:
            failures.append(f"segment {index} recovery is below 30 seconds")

    peak_positions = [
        index for index, item in enumerate(intervals) if _role(item) == "peak"
    ]
    main_positions = [
        index for index, item in enumerate(intervals) if _role(item) in MAIN_ROLES
    ]
    if not peak_positions:
        failures.append("hard workout is missing peak")
    elif main_positions:
        start = min(main_positions)
        end = max(main_positions)
        span = end - start
        last_third_start = start + (span * 2) // 3 if span else start
        if max(peak_positions) < last_third_start:
            failures.append("hard peak is not in the final third of main work")

    if peak_positions:
        peak_index = max(peak_positions)
        post_peak = [
            item
            for item in intervals[peak_index + 1 :]
            if _role(item) != "cooldown"
        ]
        easy_post_peak = sum(
            int(item.get("duration_seconds", 0) or 0)
            for item in post_peak
            if (_intensity_midpoint(item) or 100.0) <= 70
        )
        minimum_easy = 300 if target_duration >= 40 else 30
        if easy_post_peak < minimum_easy:
            failures.append(
                "hard workout lacks required decreasing effort after peak"
            )

    if target_duration > 30 and not any(
        _role(item) == "reset" for item in intervals
    ):
        failures.append("long hard workout is missing an easier reset")

    metrics = workout.get("difficulty_metrics")
    if (
        not isinstance(metrics, dict)
        or metrics.get("validation_status")
        != "hypothesis_pending_post_workout_feedback"
    ):
        failures.append("hard metrics are not marked as a hypothesis")
    elif (
        metrics.get("maximum_high_intensity_seconds_between_resets")
        != HARD_RESET_AFTER_SECONDS
        or metrics.get("reset_interval_evidence")
        != "trainer_review_assumption"
    ):
        failures.append("hard reset interval is not labeled as a trainer assumption")

    uninterrupted_hard_work = 0
    for item in intervals:
        if (
            _role(item) in MAIN_ROLES
            and float(item.get("rpe", 0) or 0) >= 8
        ):
            uninterrupted_hard_work += int(
                item.get("duration_seconds", 0) or 0
            )
            if uninterrupted_hard_work > HARD_RESET_AFTER_SECONDS:
                failures.append("hard workout exceeds 15 minutes without a reset")
                break
        elif _role(item) == "reset":
            uninterrupted_hard_work = 0

    if _contains_forbidden_output_term(workout):
        failures.append("generated output contains a forbidden physiological term")
    return failures


def _contains_forbidden_output_term(value: Any) -> bool:
    if isinstance(value, dict):
        return any(
            any(token in str(key).lower() for token in ("ftp", "watt"))
            or _contains_forbidden_output_term(child)
            for key, child in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(_contains_forbidden_output_term(child) for child in value)
    if isinstance(value, str):
        lowered = value.lower()
        return any(token in lowered for token in (" ftp", "watt"))
    return False


def _role(interval: dict[str, Any]) -> str:
    explicit = str(interval.get("role") or "").strip().lower()
    if explicit:
        return explicit
    zone = str(interval.get("zone") or "").strip().lower().replace(" ", "_")
    return {"main_set": "main_set", "work": "main_set"}.get(zone, zone)


def _intensity_midpoint(interval: dict[str, Any]) -> float | None:
    minimum = _number(interval.get("target_intensity_percent_min"))
    maximum = _number(interval.get("target_intensity_percent_max"))
    if minimum is None or maximum is None:
        return None
    return (minimum + maximum) / 2


def _cadence_midpoint(interval: dict[str, Any]) -> float | None:
    minimum = _number(interval.get("cadence_rpm_min"))
    maximum = _number(interval.get("cadence_rpm_max"))
    if minimum is None or maximum is None:
        return _number(interval.get("cadence_rpm"))
    return (minimum + maximum) / 2


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _duration_seconds(interval: dict[str, Any]) -> int:
    duration = _number(interval.get("duration_seconds"))
    return int(duration) if duration is not None and duration.is_integer() else 0
