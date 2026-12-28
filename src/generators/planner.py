from __future__ import annotations

from dataclasses import dataclass
from typing import Any


GENERATION_VERSION = "2.0.0"
SUPPORTED_TYPES = ("HIIT", "Zone 2", "Sweet Spot", "VO2max", "Power", "Cadence")
ROUNDING_STEP_SECONDS = 5


@dataclass(frozen=True)
class DifficultyPolicy:
    work_scale: float
    recovery_scale: float
    intensity_scale: float
    minimum_warmup_scale: float


DIFFICULTY_POLICIES = {
    "beginner": DifficultyPolicy(0.75, 1.30, 0.90, 1.00),
    "intermediate": DifficultyPolicy(1.00, 1.00, 1.00, 1.00),
    "advanced": DifficultyPolicy(1.15, 0.82, 1.07, 1.12),
}


TYPE_POLICIES: dict[str, dict[str, Any]] = {
    "HIIT": {
        "work": 60,
        "recovery": 75,
        "intensity": (105, 115),
        "peak_intensity": (112, 125),
        "cadence": (90, 100),
        "rpe": 8.0,
        "training_zone": "VO2max",
        "repeats": (4, 10),
    },
    "VO2max": {
        "work": 180,
        "recovery": 180,
        "intensity": (105, 112),
        "peak_intensity": (110, 118),
        "cadence": (85, 95),
        "rpe": 8.0,
        "training_zone": "VO2max",
        "repeats": (3, 7),
    },
    "Sweet Spot": {
        "work": 480,
        "recovery": 180,
        "intensity": (88, 94),
        "peak_intensity": (92, 96),
        "cadence": (85, 95),
        "rpe": 6.5,
        "training_zone": "Sweet Spot",
        "repeats": (2, 5),
    },
    "Power": {
        "work": 25,
        "recovery": 95,
        "intensity": (120, 145),
        "peak_intensity": (130, 160),
        "cadence": (55, 70),
        "rpe": 9.0,
        "training_zone": "Neuromuscular",
        "repeats": (5, 10),
    },
    "Cadence": {
        "work": 90,
        "recovery": 90,
        "intensity": (68, 78),
        "peak_intensity": (76, 86),
        "cadence": (70, 110),
        "rpe": 5.0,
        "training_zone": "Endurance",
        "repeats": (5, 10),
    },
    "Zone 2": {
        "work": 420,
        "recovery": 90,
        "intensity": (65, 75),
        "peak_intensity": (76, 82),
        "cadence": (82, 92),
        "rpe": 4.5,
        "training_zone": "Endurance",
        "repeats": (2, 6),
    },
}


def plan_workout(
    template: dict[str, Any],
    target_minutes: int,
    workout_type: str,
    fitness_level: str = "intermediate",
) -> dict[str, Any]:
    if workout_type not in TYPE_POLICIES:
        raise ValueError(f"No planner for {workout_type}")
    if target_minutes <= 0:
        raise ValueError("duration must be positive")

    difficulty = DIFFICULTY_POLICIES.get(
        fitness_level, DIFFICULTY_POLICIES["intermediate"]
    )
    target_seconds = target_minutes * 60
    warmup_seconds = int(
        min(420, max(180, target_seconds // 6) * difficulty.minimum_warmup_scale)
    )
    cooldown_seconds = min(300, max(180, target_seconds // 9))
    if warmup_seconds + cooldown_seconds >= target_seconds:
        warmup_seconds = target_seconds // 3
        cooldown_seconds = target_seconds // 4
    main_seconds = target_seconds - warmup_seconds - cooldown_seconds

    intervals = _progressive_warmup(warmup_seconds)
    intervals.extend(
        _type_blocks(template, workout_type, fitness_level, main_seconds)
    )
    intervals.append(
        _segment(
            role="cooldown",
            block_id=f"{workout_type.lower()}-cooldown",
            repetition=1,
            duration_seconds=cooldown_seconds,
            intensity_range=(40, 55),
            rpe=2.0,
            cadence_range=(65, 80),
            training_zone="Recovery",
            inferred=True,
        )
    )
    _reconcile_exactly(intervals, target_seconds)

    for index, interval in enumerate(intervals):
        interval["order"] = index + 1
        duration = int(interval["duration_seconds"])
        if duration <= 0:
            raise ValueError(f"{workout_type} planner produced a non-positive segment")
        if duration % ROUNDING_STEP_SECONDS != 0:
            raise ValueError(f"{workout_type} planner produced an unrounded segment")

    return {
        "intervals": intervals,
        "duration_minutes": target_minutes,
        "estimated_seconds": sum(item["duration_seconds"] for item in intervals),
        "generation_version": GENERATION_VERSION,
        "planner": workout_type,
        "difficulty": fitness_level,
    }


def _progressive_warmup(total_seconds: int) -> list[dict[str, Any]]:
    phases = [
        ("warmup", "warmup-1", (45, 52), 2.0, (72, 82), "Recovery"),
        ("warmup", "warmup-2", (55, 62), 3.0, (78, 88), "Endurance"),
        ("activation", "activation-1", (60, 68), 4.0, (82, 92), "Tempo"),
    ]
    allocations = _allocate_seconds(total_seconds, (5, 3, 2))
    return [
        _segment(
            role=role,
            block_id=block_id,
            repetition=index,
            duration_seconds=duration,
            intensity_range=intensity_range,
            rpe=rpe,
            cadence_range=cadence_range,
            training_zone=training_zone,
            inferred=True,
        )
        for index, ((role, block_id, intensity_range, rpe, cadence_range, training_zone), duration) in enumerate(
            zip(phases, allocations), start=1
        )
    ]


def _type_blocks(
    template: dict[str, Any],
    workout_type: str,
    fitness_level: str,
    total_seconds: int,
) -> list[dict[str, Any]]:
    policy = TYPE_POLICIES[workout_type]
    difficulty = DIFFICULTY_POLICIES[fitness_level]

    source_work = max(20, int(template.get("work_duration_seconds") or policy["work"]))
    source_rest = max(20, int(template.get("rest_duration_seconds") or policy["recovery"]))
    source_cycle = source_work + source_rest
    target_work = max(20, int(round(source_work * difficulty.work_scale)))
    target_rest = max(20, int(round(source_rest * difficulty.recovery_scale)))

    minimum, maximum = policy["repeats"]
    estimated_count = round(total_seconds / max(1, (source_cycle)))
    if workout_type in {"Zone 2", "Sweet Spot"}:
        estimated_count = round(total_seconds / max(1, target_work + target_rest))
    repeat_count = max(minimum, min(maximum, max(1, estimated_count)))
    target_cycle = target_work + target_rest
    if total_seconds < minimum * target_cycle:
        repeat_count = max(1, min(minimum, total_seconds // target_cycle or 1))

    cycle_allocations = _allocate_seconds(total_seconds, (target_work, target_rest) * repeat_count)
    work_range, rest_range = _power_ranges(policy, difficulty)
    work_cadence = _cadence_range(policy, template)

    intervals: list[dict[str, Any]] = []
    for repetition in range(1, repeat_count + 1):
        is_peak = repetition == repeat_count
        work_seconds = cycle_allocations[(repetition - 1) * 2]
        rest_seconds = cycle_allocations[(repetition - 1) * 2 + 1]
        if workout_type == "Cadence":
            interval_cadence, role = _cadence_drill_range(repetition)
        else:
            interval_cadence = work_cadence
            role = "main_set"
        current_work_range = _scaled_range(
            policy["peak_intensity"] if is_peak else policy["intensity"],
            difficulty.intensity_scale,
        )
        if not is_peak:
            current_work_range = work_range
        interval_role = "peak" if is_peak and workout_type != "Cadence" else role
        intervals.append(
            _segment(
                role=interval_role,
                block_id=f"{workout_type.lower().replace(' ', '-')}-{repetition}",
                repetition=repetition,
                duration_seconds=work_seconds,
                intensity_range=current_work_range,
                rpe=min(10.0, float(policy["rpe"]) + (0.5 if is_peak else 0)),
                cadence_range=interval_cadence,
                training_zone=policy["training_zone"],
                inferred=True,
                recovery_after_seconds=rest_seconds,
            )
        )
        intervals.append(
            _segment(
                role="recovery",
                block_id=f"{workout_type.lower().replace(' ', '-')}-recovery-{repetition}",
                repetition=repetition,
                duration_seconds=rest_seconds,
                intensity_range=rest_range,
                rpe=2.0,
                cadence_range=_recovery_cadence(interval_cadence),
                training_zone="Recovery",
                inferred=True,
            )
        )
    return intervals


def _segment(
    *,
    role: str,
    block_id: str,
    repetition: int,
    duration_seconds: int,
    intensity_range: tuple[float, float],
    rpe: float,
    cadence_range: tuple[float, float],
    training_zone: str,
    inferred: bool,
    recovery_after_seconds: int | None = None,
) -> dict[str, Any]:
    minimum_intensity, maximum_intensity = intensity_range
    cadence_minimum, cadence_maximum = cadence_range
    midpoint_rpm = round((cadence_minimum + cadence_maximum) / 2)
    legacy_zone = {
        "warmup": "warmup",
        "activation": "warmup",
        "recovery": "recovery",
        "cooldown": "cooldown",
    }.get(role, "main set")
    result: dict[str, Any] = {
        "role": role,
        "zone": legacy_zone,
        "block_id": block_id,
        "repetition": repetition,
        "duration_seconds": int(duration_seconds),
        "rpe": round(rpe, 1),
        "training_zone": training_zone,
        "target_intensity_percent_min": round(minimum_intensity, 1),
        "target_intensity_percent_max": round(maximum_intensity, 1),
        "cadence_rpm_min": cadence_minimum,
        "cadence_rpm_max": cadence_maximum,
        "cadence_rpm": midpoint_rpm,
        "power_source": "inferred_policy",
        "source": {"inferred": inferred, "confidence": 0.85},
        "description": role.replace("_", " "),
        "start_time": "",
        "end_time": "",
        "power_level": _legacy_rpe(rpe),
        "intensity_level": round(rpe, 1),
    }
    if recovery_after_seconds is not None:
        result["recovery_after_seconds"] = int(recovery_after_seconds)
    return result


def _power_ranges(
    policy: dict[str, Any], difficulty: DifficultyPolicy
) -> tuple[tuple[float, float], tuple[float, float]]:
    work = _scaled_range(policy["intensity"], difficulty.intensity_scale)
    rest_intensity = (45, 58) if policy["training_zone"] != "Neuromuscular" else (40, 52)
    return work, rest_intensity


def _scaled_range(values: tuple[int, int], scale: float) -> tuple[float, float]:
    return tuple(round(max(35, min(180, value * scale)), 1) for value in values)


def _cadence_range(
    policy: dict[str, Any], template: dict[str, Any]
) -> tuple[float, float]:
    configured = template.get("cadence_by_zone", {}).get("main set")
    if isinstance(configured, dict):
        minimum = _finite_number(configured.get("min"))
        maximum = _finite_number(configured.get("max"))
        if minimum and maximum and 40 <= minimum <= maximum <= 140:
            return minimum, maximum
    source = _finite_number(template.get("default_cadence_rpm"))
    if source and 50 <= source <= 130:
        return max(45.0, source - 5), min(140.0, source + 5)
    return policy["cadence"]


def _cadence_drill_range(repetition: int) -> tuple[tuple[float, float], str]:
    if repetition % 2:
        return (68, 78), "cadence_low"
    return (100, 112), "cadence_high"


def _recovery_cadence(work: tuple[float, float]) -> tuple[float, float]:
    midpoint = (work[0] + work[1]) / 2
    target = max(65, min(92, midpoint))
    return max(50.0, target - 5), min(100.0, target + 5)


def _finite_number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def _legacy_rpe(value: float) -> str:
    return f"{int(value) if float(value).is_integer() else round(value, 1)}/10"


def _allocate_seconds(total: int, weights: tuple[int, ...]) -> list[int]:
    if not weights:
        return []
    total = max(len(weights), int(total))
    weight_total = sum(max(1, value) for value in weights)
    allocation = [
        max(1, int(round(total * max(1, weight) / weight_total))) for weight in weights
    ]
    delta = total - sum(allocation)
    for index in range(abs(delta)):
        position = index % len(allocation)
        if delta > 0:
            allocation[position] += 1
        elif allocation[position] > 1:
            allocation[position] -= 1
    return allocation


def _reconcile_exactly(intervals: list[dict[str, Any]], target_seconds: int) -> None:
    if target_seconds <= 0 or target_seconds % ROUNDING_STEP_SECONDS != 0:
        raise ValueError("Target duration must be a positive 5-second step")

    for item in intervals:
        duration = int(item["duration_seconds"])
        if duration <= 0:
            raise ValueError("Cannot round a non-positive workout segment")
        item["duration_seconds"] = max(
            ROUNDING_STEP_SECONDS,
            _round_to_five_seconds(duration),
        )

    delta = target_seconds - sum(int(item["duration_seconds"]) for item in intervals)
    if delta == 0:
        _sync_recovery_durations(intervals)
        return

    neutral_candidates = [
        item
        for item in intervals
        if item.get("role") in {"cooldown", "recovery", "warmup"}
    ]
    priority = {"cooldown": 0, "recovery": 1, "warmup": 2}
    neutral_candidates.sort(
        key=lambda item: priority.get(str(item.get("role")), 3)
    )
    for item in neutral_candidates:
        current = int(item["duration_seconds"])
        if delta > 0:
            item["duration_seconds"] = current + delta
            delta = 0
            break
        reduction = min(current - ROUNDING_STEP_SECONDS, -delta)
        item["duration_seconds"] = current - reduction
        delta += reduction
        if delta == 0:
            break
    if delta:
        raise ValueError(
            "Unable to reconcile 5-second workout durations with positive neutral segments"
        )
    _sync_recovery_durations(intervals)


def _round_to_five_seconds(duration: int) -> int:
    quotient, remainder = divmod(duration, ROUNDING_STEP_SECONDS)
    return (quotient + (1 if remainder >= 3 else 0)) * ROUNDING_STEP_SECONDS


def _sync_recovery_durations(intervals: list[dict[str, Any]]) -> None:
    for index, item in enumerate(intervals[:-1]):
        next_item = intervals[index + 1]
        if (
            item.get("recovery_after_seconds") is not None
            and next_item.get("role") == "recovery"
        ):
            item["recovery_after_seconds"] = int(
                next_item["duration_seconds"]
            )
