from __future__ import annotations

import json
import os
from copy import deepcopy
from typing import Any

from generators.pattern_analyzer import (
    TEMPLATE_SCHEMA_VERSION,
    DEFAULT_TEMPLATES_PATH,
    STANDARD_DURATIONS,
    TEMPLATE_VERSION,
    analyze_patterns,
    mirror_workouts_to_processed,
    save_templates,
)


def load_templates(path: str = DEFAULT_TEMPLATES_PATH) -> dict[str, Any]:
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Template artifact missing: {path}. Rebuild templates explicitly before startup."
        )
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    templates = payload.get("templates", {})
    hiit = templates.get("HIIT", {})
    if hiit and "60" not in hiit:
        source_key = str(max(int(duration) for duration in hiit))
        template = deepcopy(hiit[source_key])
        template["duration_minutes"] = 60
        hiit["60"] = template
    metadata = payload.get("metadata", {})
    version = metadata.get("template_version")
    schema_version = metadata.get("schema_version")
    if version != TEMPLATE_VERSION or schema_version != TEMPLATE_SCHEMA_VERSION:
        raise ValueError(
            f"Stale template artifact {path}: expected version {TEMPLATE_VERSION}/"
            f"schema {TEMPLATE_SCHEMA_VERSION}, found {version}/{schema_version}"
        )
    return payload


def get_template(
    workout_type: str, duration: int, path: str = DEFAULT_TEMPLATES_PATH
) -> dict[str, Any] | None:
    payload = load_templates(path)
    templates = payload.get("templates", {})
    if workout_type not in templates:
        return None

    durations = templates[workout_type]
    exact = durations.get(str(duration))
    if exact:
        return exact

    available = sorted(int(key) for key in durations.keys())
    if not available:
        return None
    closest = min(available, key=lambda value: abs(value - duration))
    template = dict(durations[str(closest)])
    template["extrapolated_from_minutes"] = closest
    return template


def get_available_durations(
    workout_type: str, path: str = DEFAULT_TEMPLATES_PATH
) -> list[int]:
    payload = load_templates(path)
    templates = payload.get("templates", {})
    if workout_type not in templates:
        return []

    durations = templates[workout_type]
    available = {int(key) for key in durations.keys()}
    return sorted(available)
