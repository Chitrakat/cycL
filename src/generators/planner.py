from __future__ import annotations

from dataclasses import dataclass
from typing import Any


GENERATION_VERSION = "2.0.0"
SUPPORTED_TYPES = ("HIIT", "Zone 2", "Sweet Spot", "VO2max", "Power", "Cadence")
ROUNDING_STEP_SECONDS = 5
MAIN_SET_ROLES = {"main_set", "peak", "cadence_low", "cadence_high"}
HIGH_INTENSITY_RPE = 8.0
HARD_RESET_AFTER_SECONDS = 15 * 60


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

HARD_DURATION_POLICIES: dict[int, dict[str, Any]] = {
    20: {
        "warmup": 270,
        "cooldown": 150,
        "taper": 60,
        "high_intensity_minutes": {
            "HIIT": 8,
            "VO2max": 8,
            "Sweet Spot": 8,
            "Power": 5,
            "Cadence": 4,
            "Zone 2": 4,
        },
    },
    30: {
        "warmup": 330,
        "cooldown": 180,
        "taper": 120,
        "high_intensity_minutes": {
            "HIIT": 12,
            "VO2max": 12,
            "Sweet Spot": 12,
            "Power": 7,
            "Cadence": 6,
            "Zone 2": 6,
        },
    },
    40: {
        "warmup": 390,
        "cooldown": 240,
        "taper": 300,
        "high_intensity_minutes": {
            "HIIT": 16,
            "VO2max": 16,
            "Sweet Spot": 16,
            "Power": 10,
            "Cadence": 9,
            "Zone 2": 9,
        },
    },
    60: {
        "warmup": 480,
        "cooldown": 300,
        "taper": 300,
        "high_intensity_minutes": {
            "HIIT": 25,
            "VO2max": 25,
            "Sweet Spot": 25,
            "Power": 16,
            "Cadence": 14,
            "Zone 2": 14,
        },
    },
}

HARD_TYPE_POLICIES: dict[str, dict[str, Any]] = {
    "HIIT": {
        "work_intensity": (112, 122),
        "peak_intensity": (120, 132),
        "work_rpe": 8.0,
        "peak_rpe": 9.0,
        "recovery_ratio_floor": 0.40,
        "cadence": (90, 100),
        "blocks": (4, 5, 6, 8),
    },
    "VO2max": {
        "work_intensity": (112, 120),
        "peak_intensity": (118, 128),
        "work_rpe": 8.0,
        "peak_rpe": 9.0,
        "recovery_ratio_floor": 0.50,
        "cadence": (85, 95),
        "blocks": (2, 3, 4, 5),
    },
    "Sweet Spot": {
        "work_intensity": (96, 102),
        "peak_intensity": (100, 108),
        "work_rpe": 8.0,
        "peak_rpe": 8.5,
        "recovery_ratio_floor": 0.25,
        "cadence": (82, 92),
        "blocks": (1, 2, 2, 3),
    },
    "Power": {
        "work_intensity": (130, 145),
        "peak_intensity": (145, 160),
        "work_rpe": 9.0,
        "peak_rpe": 10.0,
        "recovery_ratio_floor": 1.00,
        "cadence": (55, 70),
        "blocks": (5, 6, 8, 10),
    },
    "Cadence": {
        "work_intensity": (88, 96),
        "peak_intensity": (94, 102),
        "work_rpe": 8.0,
        "peak_rpe": 8.5,
        "recovery_ratio_floor": 0.50,
        "cadence": (70, 110),
        "blocks": (4, 5, 6, 8),
    },
    "Zone 2": {
        "work_intensity": (88, 94),
        "peak_intensity": (90, 98),
        "work_rpe": 8.0,
        "peak_rpe": 8.0,
        "recovery_ratio_floor": 0.15,
        "cadence": (82, 92),
        "blocks": (1, 1, 2, 2),
    },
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

    target_seconds = target_minutes * 60
    if fitness_level == "advanced":
        intervals = _hard_workout(
            target_minutes,
            workout_type,
            template,
        )
    else:
        difficulty = DIFFICULTY_POLICIES.get(
            fitness_level, DIFFICULTY_POLICIES["intermediate"]
        )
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
    metrics = _difficulty_metrics(intervals, fitness_level)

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
        "difficulty_metrics": metrics,
    }


def _hard_workout(
    target_minutes: int,
    workout_type: str,
    template: dict[str, Any],
) -> list[dict[str, Any]]:
    if target_minutes not in HARD_DURATION_POLICIES:
        raise ValueError(
            f"No hard policy for {workout_type} and {target_minutes} minutes"
        )
    duration_policy = HARD_DURATION_POLICIES[target_minutes]
    type_policy = HARD_TYPE_POLICIES[workout_type]
    duration_index = (20, 30, 40, 60).index(target_minutes)
    target_seconds = target_minutes * 60
    warmup_seconds = int(duration_policy["warmup"])
    cooldown_seconds = int(duration_policy["cooldown"])
    taper_seconds = int(duration_policy["taper"])
    main_seconds = target_seconds - warmup_seconds - cooldown_seconds
    high_intensity_seconds = int(
        duration_policy["high_intensity_minutes"][workout_type] * 60
    )
    block_count = int(type_policy["blocks"][duration_index])
    recovery_seconds = _round_up_to_five(
        int(
            round(
                high_intensity_seconds
                * float(type_policy["recovery_ratio_floor"])
            )
        )
    )
    if block_count > 1:
        recovery_seconds = max(
            recovery_seconds,
            (block_count - 1) * ROUNDING_STEP_SECONDS
            * (30 // ROUNDING_STEP_SECONDS),
        )
    base_seconds = main_seconds - high_intensity_seconds - recovery_seconds - taper_seconds
    if base_seconds < 0:
        raise ValueError(
            f"Hard {workout_type} policy exceeds the {target_minutes}-minute duration"
        )

    intervals = _progressive_warmup(warmup_seconds)
    cadence = _cadence_range(TYPE_POLICIES[workout_type], template)
    if base_seconds:
        intervals.append(
            _segment(
                role="base",
                block_id=f"{workout_type.lower().replace(' ', '-')}-base",
                repetition=1,
                duration_seconds=base_seconds,
                intensity_range=(65, 75),
                rpe=5.5,
                cadence_range=cadence,
                training_zone="Endurance",
                inferred=True,
            )
        )

    intervals.extend(
        _hard_intervals(
            workout_type,
            target_minutes,
            high_intensity_seconds,
            recovery_seconds,
            block_count,
            cadence,
        )
    )
    intervals.extend(_hard_taper(taper_seconds))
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
    return intervals


def _hard_intervals(
    workout_type: str,
    target_minutes: int,
    work_seconds: int,
    recovery_seconds: int,
    block_count: int,
    cadence: tuple[float, float],
) -> list[dict[str, Any]]:
    policy = HARD_TYPE_POLICIES[workout_type]
    work_allocations = _allocate_rounded_seconds(work_seconds, (1,) * block_count)
    recovery_allocations = (
        _allocate_rounded_seconds(recovery_seconds, (1,) * (block_count - 1))
        if block_count > 1
        else [recovery_seconds] if recovery_seconds else []
    )
    if recovery_allocations and any(seconds < 30 for seconds in recovery_allocations):
        raise ValueError(f"Hard {workout_type} recovery fell below 30 seconds")

    intervals: list[dict[str, Any]] = []
    reset_gaps: set[int] = set()
    if target_minutes >= 40 and block_count > 1:
        cumulative = 0
        for index, duration in enumerate(work_allocations[:-1]):
            cumulative += duration
            next_duration = work_allocations[index + 1]
            if cumulative + next_duration > HARD_RESET_AFTER_SECONDS:
                reset_gaps.add(index)
                cumulative = 0
        if not reset_gaps:
            reset_gaps.add((block_count - 1) // 2)
    for index, duration in enumerate(work_allocations):
        is_peak = index == block_count - 1
        if workout_type == "Cadence" and not is_peak:
            work_cadence, role = _cadence_drill_range(index + 1)
        else:
            work_cadence = tuple(float(value) for value in policy["cadence"])
            role = "peak" if is_peak else "main_set"
        intervals.append(
            _segment(
                role=role,
                block_id=f"{workout_type.lower().replace(' ', '-')}-{index + 1}",
                repetition=index + 1,
                duration_seconds=duration,
                intensity_range=(
                    policy["peak_intensity"]
                    if is_peak
                    else policy["work_intensity"]
                ),
                rpe=float(
                    policy["peak_rpe"] if is_peak else policy["work_rpe"]
                ),
                cadence_range=work_cadence,
                training_zone=TYPE_POLICIES[workout_type]["training_zone"],
                inferred=True,
            )
        )
        if index >= len(work_allocations) - 1 and block_count > 1:
            continue
        if block_count > 1 and index >= len(recovery_allocations):
            continue
        recovery_index = 0 if block_count == 1 else index
        is_reset = index in reset_gaps
        intervals.append(
            _segment(
                role="reset" if is_reset else "recovery",
                block_id=(
                    f"{workout_type.lower().replace(' ', '-')}-reset"
                    if is_reset
                    else f"{workout_type.lower().replace(' ', '-')}-recovery-{index + 1}"
                ),
                repetition=index + 1,
                duration_seconds=recovery_allocations[recovery_index],
                intensity_range=(45, 58),
                rpe=2.5,
                cadence_range=_recovery_cadence(work_cadence),
                training_zone="Recovery",
                inferred=True,
            )
        )
    return intervals


def _hard_taper(total_seconds: int) -> list[dict[str, Any]]:
    allocations = _allocate_rounded_seconds(total_seconds, (2, 1))
    phases = (
        ("taper", (58, 68), 4.0),
        ("taper_easy", (48, 58), 3.0),
    )
    return [
        _segment(
            role=role,
            block_id=f"hard-taper-{index}",
            repetition=index,
            duration_seconds=duration,
            intensity_range=intensity,
            rpe=rpe,
            cadence_range=(68, 82),
            training_zone="Recovery",
            inferred=True,
        )
        for index, ((role, intensity, rpe), duration) in enumerate(
            zip(phases, allocations), start=1
        )
    ]


def _difficulty_metrics(
    intervals: list[dict[str, Any]], fitness_level: str
) -> dict[str, Any]:
    high_intensity = [
        item
        for item in intervals
        if item.get("role") in MAIN_SET_ROLES
        and float(item.get("rpe", 0)) >= HIGH_INTENSITY_RPE
    ]
    work = [
        item for item in intervals if item.get("role") in MAIN_SET_ROLES
    ]
    main_phase_seconds = sum(
        int(item["duration_seconds"])
        for item in intervals
        if item.get("role") not in {
            "warmup",
            "activation",
            "cooldown",
        }
    )
    high_intensity_seconds = sum(
        int(item["duration_seconds"]) for item in high_intensity
    )
    work_seconds = sum(int(item["duration_seconds"]) for item in work)
    recovery_seconds = sum(
        int(item["duration_seconds"])
        for item in intervals
        if item.get("role") in {"recovery", "reset"}
    )
    peak_rpe = max(
        (float(item.get("rpe", 0)) for item in work),
        default=0.0,
    )
    result = {
        "total_high_intensity_seconds": high_intensity_seconds,
        "total_high_intensity_minutes": high_intensity_seconds / 60,
        "main_set_high_intensity_share": round(
            high_intensity_seconds / main_phase_seconds, 4
        )
        if main_phase_seconds
        else 0.0,
        "peak_rpe": peak_rpe,
        "hard_block_count": len(high_intensity),
        "recovery_seconds_per_work_second": round(
            recovery_seconds / work_seconds, 4
        )
        if work_seconds
        else 0.0,
        "high_intensity_definition": "rpe >= 8",
        "validation_status": (
            "hypothesis_pending_post_workout_feedback"
            if fitness_level == "advanced"
            else "existing_policy_baseline"
        ),
    }
    if fitness_level == "advanced":
        result["maximum_high_intensity_seconds_between_resets"] = (
            HARD_RESET_AFTER_SECONDS
        )
        result["reset_interval_evidence"] = "trainer_review_assumption"
    return result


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


def _allocate_rounded_seconds(total: int, weights: tuple[int, ...]) -> list[int]:
    if total < len(weights) * ROUNDING_STEP_SECONDS:
        raise ValueError("Insufficient duration for positive 5-second segments")
    units = total // ROUNDING_STEP_SECONDS
    if total % ROUNDING_STEP_SECONDS:
        raise ValueError("Total must be a 5-second multiple")
    weight_total = sum(max(1, weight) for weight in weights)
    allocation = [1] * len(weights)
    remaining = units - len(weights)
    apportioned = [
        int(remaining * max(1, weight) / weight_total)
        for weight in weights
    ]
    for index, value in enumerate(apportioned):
        allocation[index] += value
    difference = units - sum(allocation)
    for index in range(difference):
        allocation[index % len(allocation)] += 1
    return [value * ROUNDING_STEP_SECONDS for value in allocation]


def _round_up_to_five(seconds: int) -> int:
    return (
        (seconds + ROUNDING_STEP_SECONDS - 1)
        // ROUNDING_STEP_SECONDS
        * ROUNDING_STEP_SECONDS
    )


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
