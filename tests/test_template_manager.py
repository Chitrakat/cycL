from __future__ import annotations

import json
import os

from generators.template_manager import get_template, load_templates
from generators.pattern_analyzer import analyze_patterns, save_templates


def test_load_templates_reads_explicitly_built_file(tmp_path, monkeypatch):
    template_path = tmp_path / "workout_templates.json"
    processed_dir = tmp_path / "processed"
    processed_dir.mkdir()

    sample = {
        "video_id": "x",
        "workout_type": "HIIT",
        "duration_minutes": 30,
        "intervals": [
            {
                "duration_seconds": 60,
                "zone": "main set",
                "power_level": "7/10",
                "cadence_rpm": 90,
            }
        ],
    }
    with open(processed_dir / "sample.json", "w", encoding="utf-8") as handle:
        json.dump(sample, handle)

    monkeypatch.setattr(
        "generators.pattern_analyzer.DEFAULT_PROCESSED_GLOB",
        str(processed_dir / "*.json"),
    )
    monkeypatch.setattr(
        "generators.pattern_analyzer.DEFAULT_TEMPLATES_PATH",
        str(template_path),
    )
    monkeypatch.setattr(
        "generators.template_manager.DEFAULT_TEMPLATES_PATH",
        str(template_path),
    )

    save_templates(
        analyze_patterns(processed_glob=str(processed_dir / "*.json")),
        str(template_path),
    )
    payload = load_templates(str(template_path))
    assert payload["templates"]["HIIT"]

    template = get_template("HIIT", 30, str(template_path))
    assert template is not None


def test_load_templates_rejects_stale_runtime_artifact(tmp_path):
    template_path = tmp_path / "workout_templates.json"
    template_path.write_text('{"metadata":{"template_version":1}}', encoding="utf-8")

    try:
        load_templates(str(template_path))
    except ValueError as error:
        assert "Stale template artifact" in str(error)
    else:
        raise AssertionError("stale template artifact was accepted")
