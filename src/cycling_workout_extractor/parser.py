from __future__ import annotations

import logging
import re
from typing import Any

from youtube_transcript_api import NoTranscriptFound, TranscriptsDisabled, YouTubeTranscriptApi

from cycling_workout_extractor.utils import seconds_to_mmss

PARSER_VERSION = "2.0.0"
logger = logging.getLogger(__name__)

_TIMESTAMP = r"(?:\d{1,2}:)?\d{1,2}:\d{2}(?:\.\d+)?"
_RANGE_SEPARATOR = r"\s*(?:[-–—]|to)\s*"
_TIMESTAMP_LINE = re.compile(
    rf"^\s*(?:[-*•]\s*)?(?P<start>{_TIMESTAMP})"
    rf"(?:{_RANGE_SEPARATOR}(?P<end>{_TIMESTAMP}))?"
    rf"\s*(?:[-–—:|]\s*)?(?P<text>.+?)\s*$",
    re.IGNORECASE,
)

POWER_PATTERNS = [
    re.compile(r"(?P<level>\d{1,2}(?:\.\d+)?)\s*/\s*10"),
    re.compile(r"(?P<level>\d{1,2}(?:\.\d+)?)\s*out\s*of\s*10"),
    re.compile(r"(?:rpe|effort\s*level)\s*(?:of|:)?\s*(?P<level>\d{1,2}(?:\.\d+)?)"),
]

WORD_NUMBERS = {
    "a": 1,
    "an": 1,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "fifteen": 15,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
    "hundred": 100,
}

ZONE_KEYWORDS = {
    "warmup": "warmup",
    "warm up": "warmup",
    "main set": "main set",
    "recovery": "recovery",
    "cooldown": "cooldown",
    "cool down": "cooldown",
}


def parse_description_timestamps(
    description: str, total_duration_seconds: int
) -> list[dict[str, Any]]:
    matches: list[tuple[int, int | None, str]] = []

    for line in description.splitlines():
        match = _TIMESTAMP_LINE.match(line.strip())
        if not match:
            continue
        text = match.group("text").strip()
        if not text:
            continue
        start_seconds = _parse_timestamp_seconds(match.group("start"))
        end_token = match.group("end")
        end_seconds = _parse_timestamp_seconds(end_token) if end_token else None
        matches.append((start_seconds, end_seconds, text))

    intervals: list[dict[str, Any]] = []
    for idx, (start_seconds, explicit_end, text) in enumerate(matches):
        end_seconds = explicit_end
        if end_seconds is None and idx + 1 < len(matches):
            end_seconds = matches[idx + 1][0]
        if end_seconds is None and total_duration_seconds:
            end_seconds = total_duration_seconds
        if end_seconds is not None and end_seconds < start_seconds:
            end_seconds = None

        interval = _build_interval(start_seconds, end_seconds, text)
        interval["source"] = "description"
        interval["parser_version"] = PARSER_VERSION
        intervals.append(interval)

    return intervals


def parse_transcript_intervals(
    video_id: str, total_duration_seconds: int
) -> list[dict[str, Any]]:
    try:
        transcript = _fetch_transcript(video_id)
    except (TranscriptsDisabled, NoTranscriptFound):
        return []
    except Exception:  # noqa: BLE001 - transcript evidence is optional
        return []

    if not transcript:
        return []

    intervals: list[dict[str, Any]] = []
    for segment in transcript:
        text = str(_segment_value(segment, "text", "")).strip()
        lower = text.lower()

        if not (_extract_power(lower) or _extract_cadence(lower) or _extract_zone(lower)):
            continue

        start_seconds = int(float(_segment_value(segment, "start", 0) or 0))
        duration_override = _extract_duration_override(lower)
        duration_seconds = duration_override
        if duration_seconds is None:
            duration_seconds = int(
                round(float(_segment_value(segment, "duration", 0) or 0))
            )
        end_seconds = start_seconds + duration_seconds if duration_seconds else None
        if end_seconds and total_duration_seconds:
            end_seconds = min(end_seconds, total_duration_seconds)
        if end_seconds is not None:
            duration_seconds = end_seconds - start_seconds

        interval = _build_interval(start_seconds, end_seconds, text)
        interval.update(
            {
                "duration_seconds": duration_seconds or 0,
                "source": "transcript",
                "parser_version": PARSER_VERSION,
            }
        )
        intervals.append(interval)

    return _merge_adjacent_transcript_events(intervals)


def merge_timeline_events(
    description_events: list[dict[str, Any]],
    transcript_events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Merge evidence sources while retaining description chapters as canonical."""
    events = sorted(
        [dict(event) for event in description_events]
        + [dict(event) for event in transcript_events],
        key=lambda item: (_event_start(item), -_event_end(item)),
    )
    if not events:
        return []

    merged: list[dict[str, Any]] = []
    for event in events:
        match_index = _find_containing_or_duplicate_event(merged, event)
        if match_index is None:
            merged.append(event)
            continue

        current = merged[match_index]
        donor = event
        if (
            event.get("source") == "description"
            and current.get("source") != "description"
        ):
            current, donor = event, current
            merged[match_index] = current

        for field in (
            "zone",
            "power_level",
            "power_watts",
            "ftp_percent",
            "rpe",
            "rpe_min",
            "rpe_max",
            "cadence_rpm",
            "cadence_rpm_min",
            "cadence_rpm_max",
            "duration_seconds_min",
            "duration_seconds_max",
        ):
            if _is_missing(current.get(field)) and not _is_missing(donor.get(field)):
                current[field] = donor[field]

        source_values = {current.get("source"), donor.get("source")} - {None, ""}
        current["source"] = (
            next(iter(source_values))
            if len(source_values) == 1
            else "description+transcript"
        )
        descriptions = [current.get("description"), donor.get("description")]
        current["description"] = "; ".join(
            dict.fromkeys(value for value in descriptions if value)
        )
        source_texts = [current.get("source_text"), donor.get("source_text")]
        current["source_text"] = "; ".join(
            dict.fromkeys(value for value in source_texts if value)
        )

    return sorted(merged, key=lambda item: _event_start(item))


def analyze_timeline(
    intervals: list[dict[str, Any]], total_duration_seconds: int
) -> dict[str, Any]:
    spans = sorted(
        (
            max(0, _event_start(interval)),
            max(0, _event_end(interval)),
        )
        for interval in intervals
        if _event_end(interval) > _event_start(interval)
    )
    gaps: list[dict[str, int]] = []
    overlaps: list[dict[str, int]] = []
    covered_until = 0
    covered_seconds = 0
    overlap_seconds = 0

    for start, end in spans:
        limit_end = min(end, total_duration_seconds) if total_duration_seconds else end
        if start > covered_until:
            gap_end = min(start, total_duration_seconds) if total_duration_seconds else start
            if gap_end > covered_until:
                gaps.append(
                    {"start_seconds": covered_until, "end_seconds": gap_end,
                     "duration_seconds": gap_end - covered_until}
                )
        elif start < covered_until:
            overlap_end = min(covered_until, limit_end)
            overlap = max(0, overlap_end - start)
            if overlap:
                overlaps.append(
                    {"start_seconds": start, "end_seconds": overlap_end,
                     "duration_seconds": overlap}
                )
                overlap_seconds += overlap
        covered_seconds += max(0, limit_end - max(start, covered_until))
        covered_until = max(covered_until, limit_end)

    if total_duration_seconds and covered_until < total_duration_seconds:
        gaps.append(
            {
                "start_seconds": covered_until,
                "end_seconds": total_duration_seconds,
                "duration_seconds": total_duration_seconds - covered_until,
            }
        )

    gap_seconds = sum(gap["duration_seconds"] for gap in gaps)
    coverage_ratio = (
        round(covered_seconds / total_duration_seconds, 4)
        if total_duration_seconds
        else 0.0
    )
    for interval in intervals:
        start = _event_start(interval)
        interval["overlap_seconds"] = sum(
            overlap["duration_seconds"]
            for overlap in overlaps
            if overlap["start_seconds"] >= start
            and overlap["start_seconds"] < _event_end(interval)
        )

    return {
        "total_duration_seconds": total_duration_seconds,
        "covered_seconds": covered_seconds,
        "coverage_ratio": coverage_ratio,
        "gap_seconds": gap_seconds,
        "gaps": gaps,
        "overlap_seconds": overlap_seconds,
        "overlaps": overlaps,
    }


def _fetch_transcript(video_id: str) -> list[dict[str, Any]]:
    if hasattr(YouTubeTranscriptApi, "get_transcript"):
        return YouTubeTranscriptApi.get_transcript(video_id)

    api = YouTubeTranscriptApi() if callable(YouTubeTranscriptApi) else None
    if api and hasattr(api, "get_transcript"):
        return api.get_transcript(video_id)

    transcripts = None
    if hasattr(YouTubeTranscriptApi, "list_transcripts"):
        transcripts = YouTubeTranscriptApi.list_transcripts(video_id)
    elif api and hasattr(api, "list_transcripts"):
        transcripts = api.list_transcripts(video_id)

    if not transcripts:
        return []

    try:
        return transcripts.find_transcript(["en"]).fetch()
    except Exception:  # noqa: BLE001
        logger.debug("No manual English transcript for %s", video_id)

    try:
        return transcripts.find_generated_transcript(["en"]).fetch()
    except Exception:  # noqa: BLE001
        logger.debug("No generated English transcript for %s", video_id)

    for transcript in transcripts:
        try:
            return transcript.fetch()
        except Exception:  # noqa: BLE001
            logger.debug("Transcript fetch candidate failed for %s", video_id)
            continue

    return []


def _build_interval(
    start_seconds: int, end_seconds: int | None, text: str
) -> dict[str, Any]:
    lower = text.lower()
    power = _extract_power(lower)
    cadence = _extract_cadence(lower)
    duration_range = _extract_duration_range(lower)
    duration_seconds = end_seconds - start_seconds if end_seconds else 0
    power_fields = power or {
        "power_level": None,
        "power_watts": None,
        "ftp_percent": None,
        "rpe": None,
        "rpe_min": None,
        "rpe_max": None,
    }
    return {
        "start_time": _seconds_to_timestamp(start_seconds),
        "end_time": _seconds_to_timestamp(end_seconds) if end_seconds is not None else "",
        "duration_seconds": duration_seconds,
        "duration_seconds_min": duration_range[0],
        "duration_seconds_max": duration_range[1],
        **power_fields,
        "cadence_rpm": cadence.get("cadence_rpm"),
        "cadence_rpm_min": cadence.get("cadence_rpm_min"),
        "cadence_rpm_max": cadence.get("cadence_rpm_max"),
        "cadence_approximate": cadence.get("cadence_approximate", False),
        "zone": _extract_zone(lower) or None,
        "description": text.strip(),
        "source_text": text.strip(),
    }


def _extract_power(text: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "power_level": None,
        "power_watts": None,
        "ftp_percent": None,
        "rpe": None,
        "rpe_min": None,
        "rpe_max": None,
    }
    rpe_range = re.search(
        r"(?:rpe|effort)\s*(\d{1,2}(?:\.\d+)?)"
        rf"{_RANGE_SEPARATOR}(\d{{1,2}}(?:\.\d+)?)",
        text,
    )
    if rpe_range:
        result["rpe_min"] = float(rpe_range.group(1))
        result["rpe_max"] = float(rpe_range.group(2))

    if result["rpe_min"] is None:
        for pattern in POWER_PATTERNS:
            match = pattern.search(text)
            if match:
                result["rpe"] = float(match.group("level"))
                break

    if result["rpe"] is None and result["rpe_min"] is None:
        legacy_rpe = re.search(
            r"\blevel\s*(?P<level>\d{1,2}(?:\.\d+)?)\b", text
        )
        if legacy_rpe:
            result["rpe"] = float(legacy_rpe.group("level"))

    watts = re.search(r"(\d{2,4})\s*(?:w|watts?)\b", text)
    ftp = re.search(r"(\d{2,3})\s*%\s*(?:of\s*)?ftp\b", text)
    if watts:
        result["power_watts"] = int(watts.group(1))
        result["power_level"] = f"{int(watts.group(1))} W"
    if ftp:
        result["ftp_percent"] = int(ftp.group(1))
        result["power_level"] = f"{int(ftp.group(1))}% FTP"
    return result if any(result.values()) else {}


def _extract_cadence(text: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "cadence_rpm": None,
        "cadence_rpm_min": None,
        "cadence_rpm_max": None,
        "cadence_approximate": False,
    }
    approximate = bool(
        re.search(r"\b(?:about|around|approximately|approx\.?|roughly)\b", text)
    )
    range_match = re.search(
        rf"(?P<low>\d{{2,3}}){_RANGE_SEPARATOR}(?P<high>\d{{2,3}})\s*rpm\b",
        text,
    )
    if range_match:
        result["cadence_rpm_min"] = int(range_match.group("low"))
        result["cadence_rpm_max"] = int(range_match.group("high"))
        result["cadence_approximate"] = approximate
        return result

    scalar = re.search(
        r"(?P<prefix>about|around|approximately|approx\.?|roughly)?\s*"
        r"(?P<rpm>\d{2,3})\s*rpm\b",
        text,
    )
    if scalar:
        result["cadence_rpm"] = int(scalar.group("rpm"))
        result["cadence_approximate"] = bool(scalar.group("prefix"))
        return result

    word = re.search(
        r"(?:cadence\s*(?:of)?\s*|"
        r")(?P<word>ten|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)"
        r"\s*rpm\b",
        text,
    )
    if word:
        result["cadence_rpm"] = WORD_NUMBERS[word.group("word")]
        result["cadence_approximate"] = approximate
        return result
    cadence_number = re.search(
        r"\bcadence\s+of\s+(?P<rpm>\d{2,3})(?!\s*(?:/|%))\b", text
    )
    if cadence_number:
        result["cadence_rpm"] = int(cadence_number.group("rpm"))
        result["cadence_approximate"] = approximate
        return result
    return {}


def _extract_zone(text: str) -> str:
    for keyword, zone in ZONE_KEYWORDS.items():
        if keyword in text:
            return zone
    return ""


def _extract_duration_override(text: str) -> int | None:
    minimum, maximum = _extract_duration_range(text)
    if minimum is None or maximum is None:
        return None
    return round(minimum + (maximum - minimum) / 2)


def _extract_duration_range(text: str) -> tuple[int | None, int | None]:
    number = r"(?:\d+(?:\.\d+)?|[a-z]+)"
    unit = r"seconds?|secs?|minutes?|mins?|hours?|hrs?"
    compound_match = re.search(
        rf"(?P<minutes>{number})\s*(?P<minute_unit>minutes?|mins?)\s+"
        rf"(?:and\s+)?"
        rf"(?P<seconds>{number})\s*(?P<second_unit>seconds?|secs?)",
        text,
    )
    if compound_match:
        minutes = _natural_number(compound_match.group("minutes"))
        seconds = _natural_number(compound_match.group("seconds"))
        if minutes is not None and seconds is not None:
            total = round(minutes * 60 + seconds)
            return total, total

    a_half_match = re.search(r"\ba\s+half\s+(?P<unit>minutes?|mins?|hours?|hrs?)", text)
    if a_half_match:
        seconds = round(0.5 * _unit_multiplier(a_half_match.group("unit")))
        return seconds, seconds

    half_match = re.search(
        r"(?P<whole>[a-z]+|\d+)(?:\s*-\s*|\s+)and\s+a\s+half\s+"
        r"(?P<unit>minutes?|mins?|hours?|hrs?)",
        text,
    )
    if half_match:
        whole = _natural_number(half_match.group("whole"))
        if whole is not None:
            seconds = round((whole + 0.5) * _unit_multiplier(half_match.group("unit")))
            return seconds, seconds

    minute_half_match = re.search(
        r"\ba\s+(?P<unit>minutes?|mins?)\s+and\s+a\s+half\b", text
    )
    if minute_half_match:
        seconds = round(1.5 * _unit_multiplier(minute_half_match.group("unit")))
        return seconds, seconds

    match = re.search(
        rf"(?P<low>{number})"
        rf"{_RANGE_SEPARATOR}(?P<high>{number})\s*(?P<unit>{unit})",
        text,
    )
    if match:
        low = _natural_number(match.group("low"))
        high = _natural_number(match.group("high"))
        multiplier = _unit_multiplier(match.group("unit"))
        if low is not None and high is not None:
            return round(low * multiplier), round(high * multiplier)

    match = re.search(
        rf"(?P<value>{number})\s*(?P<unit>{unit})",
        text,
    )
    if match:
        value = _natural_number(match.group("value"))
        if value is not None:
            seconds = round(value * _unit_multiplier(match.group("unit")))
            return seconds, seconds

    return None, None


def _natural_number(token: str) -> float | None:
    try:
        return float(token)
    except ValueError:
        return float(WORD_NUMBERS[token]) if token in WORD_NUMBERS else None


def _unit_multiplier(unit: str) -> int:
    if "hour" in unit or "hr" in unit:
        return 3600
    return 60 if "min" in unit else 1


def _parse_timestamp_seconds(value: str) -> int:
    parts = value.split(":")
    seconds = float(parts[-1])
    minutes = int(parts[-2])
    hours = int(parts[-3]) if len(parts) == 3 else 0
    return int(hours * 3600 + minutes * 60 + seconds)


def _segment_value(segment: Any, key: str, default: Any) -> Any:
    if isinstance(segment, dict):
        return segment.get(key, default)
    return getattr(segment, key, default)


def _seconds_to_timestamp(value: int) -> str:
    if value >= 3600:
        hours, remainder = divmod(value, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return seconds_to_mmss(value)


def _event_start(event: dict[str, Any]) -> int:
    return _parse_timestamp_seconds(str(event.get("start_time") or "0:00"))


def _event_end(event: dict[str, Any]) -> int:
    end = str(event.get("end_time") or "")
    if end:
        return _parse_timestamp_seconds(end)
    return _event_start(event) + int(event.get("duration_seconds", 0) or 0)


def _is_missing(value: Any) -> bool:
    return value in (None, "", 0, False)


def _event_signature(event: dict[str, Any]) -> tuple[Any, ...]:
    return (
        event.get("zone"),
        event.get("rpe"),
        event.get("rpe_min"),
        event.get("rpe_max"),
        event.get("cadence_rpm"),
        event.get("cadence_rpm_min"),
        event.get("cadence_rpm_max"),
        event.get("power_watts"),
        event.get("ftp_percent"),
    )


def _find_containing_or_duplicate_event(
    merged: list[dict[str, Any]], event: dict[str, Any]
) -> int | None:
    start, end = _event_start(event), _event_end(event)
    for index in range(len(merged) - 1, -1, -1):
        current = merged[index]
        current_start, current_end = _event_start(current), _event_end(current)
        if (
            abs(start - current_start) <= 2
            and abs(end - current_end) <= 2
        ):
            return index
        if (
            current_start <= start
            and current_end >= end
            and current.get("source") != event.get("source")
        ):
            return index
        if (
            start <= current_start
            and end >= current_end
            and current.get("source") != event.get("source")
        ):
            return index
        if _event_end(current) < start - 2:
            break
    return None


def _merge_adjacent_transcript_events(
    events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    merged: list[dict[str, Any]] = []
    for event in events:
        if merged:
            previous = merged[-1]
            if (
                _event_signature(previous) == _event_signature(event)
                and abs(_event_end(previous) - _event_start(event)) <= 3
            ):
                previous_end = max(_event_end(previous), _event_end(event))
                previous["end_time"] = _seconds_to_timestamp(previous_end)
                previous["duration_seconds"] = previous_end - _event_start(previous)
                previous["description"] += f"; {event['description']}"
                previous["source_text"] += f"; {event['source_text']}"
                continue
        merged.append(event)
    return merged
