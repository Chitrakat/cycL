from __future__ import annotations

from generators.personalizer import personalize


def test_personalize_preserves_explicit_relative_intensity_range():
    intervals = [
        {
            "duration_seconds": 60,
            "target_intensity_percent_min": 100,
            "target_intensity_percent_max": 110,
            "cadence_rpm": 90,
            "role": "main_set",
        }
    ]
    result = personalize([dict(intervals[0])])[0]
    assert result["target_intensity_percent_min"] == 100
    assert result["target_intensity_percent_max"] == 110
    assert not any("ftp" in key or "watts" in key for key in result)


def test_warmup_intensity_is_clamped_for_all_fitness_levels():
    levels = ["beginner", "intermediate", "advanced"]
    for level in levels:
        intervals = [
            {
                "duration_seconds": 300,
                "power_level": "7/10",
                "intensity_level": 7.0,
                "cadence_rpm": 85,
                "zone": "warmup",
            }
        ]
        result = personalize(intervals)
        assert 1.0 <= float(result[0]["intensity_level"]) <= 4.0
        assert result[0]["power_level"] in {"1/10", "2/10", "3/10", "4/10"}


def test_warmup_has_no_rider_specific_power_values():
    base_interval = {
        "duration_seconds": 300,
        "power_level": "4/10",
        "intensity_level": 4.0,
        "cadence_rpm": 85,
        "zone": "warmup",
    }

    result = personalize([dict(base_interval)])[0]
    assert not any("watts" in key or "ftp" in key for key in result)
