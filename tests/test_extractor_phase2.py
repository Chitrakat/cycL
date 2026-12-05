from __future__ import annotations

from cycling_workout_extractor.classifier import (
    UNKNOWN_WORKOUT_TYPE,
    classify_workout_type,
    classify_workout_type_details,
)
from cycling_workout_extractor.parser import (
    PARSER_VERSION,
    analyze_timeline,
    merge_timeline_events,
    parse_description_timestamps,
    parse_transcript_intervals,
)
from cycling_workout_extractor.validator import validate_workout


CLASSIFICATION = {
    "HIIT": ["hiit", "intervals"],
    "Sweet Spot": ["sweet spot"],
    "VO2max": ["vo2", "vo2max"],
    "Zone 2": ["zone 2", "endurance"],
}
PRIORITY = ["HIIT", "VO2max", "Sweet Spot", "Zone 2"]


def test_description_parses_timestamp_formats_and_natural_durations():
    description = """
    00:00 Warmup, 90 rpm, RPE 2, 200 W, for 1.5 minutes
    01:30 - 02:30 Main set, 80-90 rpm, 7/10, 30–60 seconds
    1:00:00 Cooldown, cadence of 70
    """

    intervals = parse_description_timestamps(description, 3660)

    assert [item["start_time"] for item in intervals] == [
        "00:00",
        "01:30",
        "1:00:00",
    ]
    assert intervals[0]["duration_seconds"] == 90
    assert intervals[0]["duration_seconds_min"] == 90
    assert intervals[0]["duration_seconds_max"] == 90
    assert intervals[0]["rpe"] == 2
    assert intervals[0]["power_level"] == "200 W"
    assert intervals[0]["power_watts"] == 200
    assert intervals[1]["cadence_rpm"] is None
    assert intervals[1]["cadence_rpm_min"] == 80
    assert intervals[1]["cadence_rpm_max"] == 90
    assert intervals[1]["duration_seconds_min"] == 30
    assert intervals[1]["duration_seconds_max"] == 60
    assert intervals[2]["cadence_rpm"] == 70
    assert all(item["parser_version"] == PARSER_VERSION for item in intervals)
    assert all(item["source_text"] == item["description"] for item in intervals)


def test_transcript_events_merge_and_keep_natural_duration(monkeypatch):
    monkeypatch.setattr(
        "cycling_workout_extractor.parser._fetch_transcript",
        lambda _video_id: [
            {
                "start": 0,
                "duration": 5,
                "text": "main set 8/10 at around 90 rpm",
            },
            {
                "start": 5,
                "duration": 5,
                "text": "main set 8/10 at 90 rpm for one minute and 30 seconds",
            },
        ],
    )

    intervals = parse_transcript_intervals("video", 120)

    assert len(intervals) == 1
    assert intervals[0]["start_time"] == "00:00"
    assert intervals[0]["end_time"] == "01:35"
    assert intervals[0]["duration_seconds"] == 95
    assert intervals[0]["cadence_approximate"]
    assert intervals[0]["source"] == "transcript"


def test_merge_deduplicates_contained_transcript_and_reports_timeline():
    description_events = parse_description_timestamps(
        "0:00–1:00 Main set at 8/10\n2:00 Recovery", 180
    )
    transcript_events = [
        {
            **description_events[0],
            "start_time": "00:10",
            "end_time": "00:20",
            "duration_seconds": 10,
            "cadence_rpm": 95,
            "source": "transcript",
            "description": "hold 95 rpm",
            "source_text": "hold 95 rpm",
        }
    ]

    merged = merge_timeline_events(description_events, transcript_events)
    metadata = analyze_timeline(merged, 180)

    assert len(merged) == 2
    assert merged[0]["source"] == "description+transcript"
    assert merged[0]["cadence_rpm"] == 95
    assert metadata["gap_seconds"] == 60
    assert metadata["gaps"] == [
        {
            "start_seconds": 60,
            "end_seconds": 120,
            "duration_seconds": 60,
        }
    ]
    assert metadata["covered_seconds"] == 120
    assert metadata["coverage_ratio"] == 0.6667


def test_timeline_records_overlaps():
    intervals = parse_description_timestamps(
        "0:00-2:00 Work\n1:30-3:00 Recovery", 180
    )

    metadata = analyze_timeline(intervals, 180)

    assert metadata["overlap_seconds"] == 30
    assert metadata["overlaps"][0] == {
        "start_seconds": 90,
        "end_seconds": 120,
        "duration_seconds": 30,
    }


def test_weighted_classification_prefers_specific_title_and_is_unknown():
    result = classify_workout_type_details(
        "Sweet Spot Intervals",
        "A workout with intervals, intervals and intervals.",
        CLASSIFICATION,
        PRIORITY,
    )

    assert result["workout_type"] == "Sweet Spot"
    assert result["classification_confidence"] > 0.35
    assert (
        classify_workout_type(
            "Sweet Spot Intervals", "intervals", CLASSIFICATION, PRIORITY
        )
        == "Sweet Spot"
    )
    assert (
        classify_workout_type("Saturday ride", "Have fun", CLASSIFICATION, PRIORITY)
        == UNKNOWN_WORKOUT_TYPE
    )


def test_validator_flags_unknown_values_and_unknown_classification():
    record = {
        "video_id": "abc",
        "title": "Ride",
        "url": "https://example.test/abc",
        "workout_type": UNKNOWN_WORKOUT_TYPE,
        "classification_confidence": 0.0,
        "duration_minutes": 1,
        "intervals": [
            {
                "start_time": "00:00",
                "end_time": "01:00",
                "duration_seconds": 60,
                "cadence_rpm": None,
                "rpe": None,
            }
        ],
    }

    valid, reasons = validate_workout(record)

    assert not valid
    assert reasons == ["workout type needs review"]
