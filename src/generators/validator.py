from __future__ import annotations

from typing import Any


HIGH_INTENSITY_THRESHOLD = 90.0
TYPE_MAIN_ROLES = {
    "Power": {"main_set", "peak"},
    "Cadence": {"cadence_low", "cadence_high", "main_set", "peak"},
}


def clamp_warmup_intensity(intervals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for interval in intervals:
        if _role(interval) not in {"warmup", "activation"}:
            continue
        minimum = min(float(interval.get("target_ftp_percent_min", 50) or 50), 70)
        maximum = min(float(interval.get("target_ftp_percent_max", minimum + 5) or minimum + 5), 75)
        interval["target_ftp_percent_min"] = max(35.0, minimum)
        interval["target_ftp_percent_max"] = max(interval["target_ftp_percent_min"], maximum)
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
        duration = interval.get("duration_seconds")
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            failures.append(f"segment {index} has invalid duration")
            durations.append(0)
        elif int(duration) <= 0:
            failures.append(f"segment {index} has non-positive duration")
            durations.append(int(duration))
        else:
            durations.append(int(duration))

    duration_delta = sum(durations) - target_seconds
    if duration_delta != 0:
        failures.append("duration mismatch")

    roles = [_role(interval) for interval in intervals]
    warmup_positions = [index for index, role in enumerate(roles) if role in {"warmup", "activation"}]
    cooldown_positions = [index for index, role in enumerate(roles) if role == "cooldown"]
    if not warmup_positions or warmup_positions[0] != 0:
        failures.append("missing warmup")
    if len(warmup_positions) < 2:
        failures.append("warmup is not progressive")
    if not cooldown_positions or cooldown_positions[-1] != len(intervals) - 1:
        failures.append("missing cooldown")

    main_positions = [
        index
        for index, role in enumerate(roles)
        if role in {"main_set", "peak", "cadence_low", "cadence_high"}
    ]
    if not main_positions:
        failures.append("missing main set")
    if main_positions and warmup_positions and max(warmup_positions) > min(main_positions):
        failures.append("warmup occurs after main set")
    if cooldown_positions and main_positions and min(cooldown_positions) < max(main_positions):
        failures.append("cooldown occurs before main set")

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

        ftp_minimum = _number(interval.get("target_ftp_percent_min"))
        ftp_maximum = _number(interval.get("target_ftp_percent_max"))
        if ftp_minimum is not None or ftp_maximum is not None:
            if (
                ftp_minimum is None
                or ftp_maximum is None
                or ftp_minimum > ftp_maximum
                or ftp_minimum < 30
                or ftp_maximum > 180
            ):
                failures.append(f"segment {index} has invalid FTP target range")
        watts_minimum = _number(interval.get("target_watts_min"))
        watts_maximum = _number(interval.get("target_watts_max"))
        if (
            watts_minimum is not None
            and watts_maximum is not None
            and watts_minimum > watts_maximum
        ):
            failures.append(f"segment {index} has invalid watt range")

    main_intensities = [
        _ftp_midpoint(interval)
        for interval in intervals
        if _role(interval) in {"main_set", "peak", "cadence_low", "cadence_high"}
    ]
    warmup_intensities = [
        _ftp_midpoint(interval)
        for interval in intervals
        if _role(interval) in {"warmup", "activation"}
    ]
    valid_main = [value for value in main_intensities if value is not None]
    valid_warmup = [value for value in warmup_intensities if value is not None]
    if len(valid_warmup) > 1 and any(
        current <= previous for previous, current in zip(valid_warmup, valid_warmup[1:])
    ):
        failures.append("warmup is not progressive")
    if valid_main and valid_warmup and max(valid_main) <= max(valid_warmup) + 5:
        failures.append("workout has no meaningful peak")

    recovery_intensity_ok = True
    for interval in intervals:
        if _role(interval) != "recovery":
            continue
        recovery_midpoint = _ftp_midpoint(interval)
        if recovery_midpoint is not None and recovery_midpoint > 65:
            failures.append("recovery intensity too high")
            recovery_intensity_ok = False

    if workout_type in {"HIIT", "VO2max", "Power", "Sweet Spot"}:
        work_seconds = sum(
            int(interval["duration_seconds"])
            for interval in intervals
            if _role(interval) in {"main_set", "peak"}
        )
        recovery_seconds = sum(
            int(interval["duration_seconds"])
            for interval in intervals
            if _role(interval) == "recovery"
        )
        threshold = 0.55 if workout_type in {"HIIT", "VO2max"} else 0.20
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
                "workout has no meaningful peak",
            )
        ),
        "realism_score": max(
            0, 100 - (10 * len(unique_warnings)) - (25 * len(unique_failures))
        ),
    }


def _role(interval: dict[str, Any]) -> str:
    explicit = str(interval.get("role") or "").strip().lower()
    if explicit:
        return explicit
    zone = str(interval.get("zone") or "").strip().lower().replace(" ", "_")
    return {"main_set": "main_set", "work": "main_set"}.get(zone, zone)


def _ftp_midpoint(interval: dict[str, Any]) -> float | None:
    minimum = _number(interval.get("target_ftp_percent_min"))
    maximum = _number(interval.get("target_ftp_percent_max"))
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
    return result if result == result else None
