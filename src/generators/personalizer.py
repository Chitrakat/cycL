from __future__ import annotations

from typing import Any


def personalize(
    intervals: list[dict[str, Any]], user_ftp: int | None, fitness_level: str
) -> list[dict[str, Any]]:
    del fitness_level
    if user_ftp is None:
        return intervals
    if not 50 <= user_ftp <= 500:
        raise ValueError("FTP must be between 50 and 500 watts")

    for interval in intervals:
        role = str(interval.get("role") or interval.get("zone") or "").lower()
        minimum = _number(interval.get("target_ftp_percent_min"))
        maximum = _number(interval.get("target_ftp_percent_max"))
        if minimum is None or maximum is None or minimum > maximum:
            rpe = _number(interval.get("rpe")) or _legacy_intensity(
                interval.get("power_level")
            )
            minimum = _rpe_to_ftp(rpe, role)
            maximum = minimum + 5
        if role in {"warmup", "activation"}:
            minimum = min(minimum, 70)
            maximum = min(maximum, 75)
            interval["intensity_level"] = min(
                4.0, _number(interval.get("intensity_level")) or 3.0
            )
            interval["power_level"] = f"{round(interval['intensity_level'])}/10"

        interval["target_ftp_percent_min"] = round(minimum, 1)
        interval["target_ftp_percent_max"] = round(maximum, 1)
        interval["target_watts_min"] = int(round(user_ftp * minimum / 100))
        interval["target_watts_max"] = int(round(user_ftp * maximum / 100))
        interval["power_watts"] = round(
            (interval["target_watts_min"] + interval["target_watts_max"]) / 2
        )
        interval["ftp_watts"] = user_ftp
        interval["power_source"] = interval.get("power_source", "inferred_policy")
    return intervals


def _legacy_intensity(value: Any) -> float:
    if isinstance(value, (int, float)):
        return max(1.0, min(10.0, float(value)))
    if not isinstance(value, str) or not value:
        return 4.0
    try:
        return max(1.0, min(10.0, float(value.split("/", 1)[0])))
    except ValueError:
        return 4.0


def _rpe_to_ftp(value: float, role: Any) -> float:
    role_name = str(role or "").lower()
    if role_name in {"warmup", "recovery", "cooldown"}:
        return min(70.0, max(35.0, value * 9.0))
    return max(50.0, min(150.0, value * 13.0))


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if result == result else None
