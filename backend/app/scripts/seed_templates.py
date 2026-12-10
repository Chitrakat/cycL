"""Seed workout templates into the database.

This script loads workout templates from the JSON file into the PostgreSQL database.
Run this after running `alembic upgrade head` to create the database tables.

Usage:
    python -m app.scripts.seed_templates
"""

import json
import os
import sys
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import SessionLocal, engine
from app.db.models import WorkoutTemplate


def load_templates_from_json(file_path: str) -> list[dict]:
    """Load templates from JSON file."""
    # Keep template defaults explicit when extending supported durations.
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Templates file not found: {file_path}")
    
    with open(file_path, 'r') as f:
        data = json.load(f)
    
    templates = []
    
    # Handle dict structure: {workout_type: {duration: {...}, ...}, ...}
    if isinstance(data, dict) and 'templates' in data:
        templates_data = data['templates']
    elif isinstance(data, list):
        templates = data
        templates_data = None
    else:
        templates_data = data
    
    # Flatten the nested structure
    if isinstance(templates_data, dict):
        for workout_type, durations in templates_data.items():
            if isinstance(durations, dict):  # {duration: {...}, ...}
                for duration, template_data in durations.items():
                    if isinstance(template_data, dict):
                        # Ensure workout_type is set in the template data
                        if 'workout_type' not in template_data:
                            template_data['workout_type'] = workout_type
                        templates.append(template_data)
            else:
                # If it's not a dict, it might be a direct template
                if isinstance(durations, dict):
                    if 'workout_type' not in durations:
                        durations['workout_type'] = workout_type
                    templates.append(durations)
    elif isinstance(templates_data, list):
        templates = templates_data
    else:
        raise ValueError("Invalid template file format")

    hiit_60_exists = any(
        template.get("workout_type") == "HIIT"
        and int(template.get("duration_minutes", 0)) == 60
        for template in templates
    )
    if not hiit_60_exists:
        hiit = [
            template for template in templates if template.get("workout_type") == "HIIT"
        ]
        if hiit:
            template_60 = deepcopy(max(hiit, key=lambda item: int(item.get("duration_minutes", 0))))
            template_60["duration_minutes"] = 60
            templates.append(template_60)
    
    return templates


def seed_templates() -> None:
    """Seed workout templates into the database."""
    # Determine the path to workout_templates.json
    # It should be at ../../data/templates/workout_templates.json from this file
    script_dir = Path(__file__).parent
    template_file = script_dir.parent.parent.parent / "data" / "templates" / "workout_templates.json"
    
    print(f"Loading templates from: {template_file}")
    
    try:
        templates_data = load_templates_from_json(str(template_file))
        with open(template_file, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        artifact_version = int(payload.get("metadata", {}).get("template_version", 1))
    except (FileNotFoundError, ValueError) as e:
        print(f"Error loading templates: {e}")
        sys.exit(1)
    
    # Connect to database
    db: Session = SessionLocal()
    
    try:
        existing_count = db.query(WorkoutTemplate).count()
        print(f"Found {existing_count} existing templates in database")

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        added_count = 0
        updated_count = 0
        artifact_keys = {
            (
                template_data.get("workout_type", "Unknown"),
                int(template_data.get("duration_minutes", 60)),
            )
            for template_data in templates_data
        }
        obsolete_rows = db.query(WorkoutTemplate).all()
        removed_count = 0
        for row in obsolete_rows:
            if (row.workout_type, row.duration_minutes) in artifact_keys:
                continue
            db.delete(row)
            removed_count += 1
            print(f"  Removed stale {row.workout_type} {row.duration_minutes}m (id={row.id})")
        
        for template_data in templates_data:
            workout_type = template_data.get('workout_type', 'Unknown')
            duration = template_data.get('duration_minutes', 60)
            
            existing = db.query(WorkoutTemplate).filter(
                WorkoutTemplate.workout_type == workout_type,
                WorkoutTemplate.duration_minutes == duration
            ).first()

            name = template_data.get('name') or f"{workout_type} {duration}m"
            scaling_factors = dict(template_data.get("scaling_factors") or {})
            for key in (
                "interval_count",
                "work_duration_seconds",
                "rest_duration_seconds",
                "warmup_minutes",
                "cooldown_minutes",
                "default_power_level",
                "default_cadence_rpm",
                "cadence_by_zone",
                "blocks",
                "source_workout_ids",
                "source_confidence",
                "parser_versions",
                "schema_version",
            ):
                if key in template_data:
                    scaling_factors[key] = template_data[key]
            scaling_factors.setdefault("template_version", artifact_version)

            values = {
                "workout_type": workout_type,
                "name": name,
                "description": template_data.get('description'),
                "duration_minutes": duration,
                "ftp_percentage": template_data.get('ftp_percentage', 1.0),
                "power_profile": template_data.get('power_profile', []),
                "power_by_zone": template_data.get('power_by_zone', {}),
                "structure": template_data.get('structure', template_data.get("blocks", [])),
                "scaling_factors": scaling_factors,
                "version": template_data.get("template_version", artifact_version),
                "updated_at": now,
            }

            if existing:
                for key, value in values.items():
                    setattr(existing, key, value)
                updated_count += 1
                print(f"  Upserted {workout_type} {duration}m (id={existing.id})")
            else:
                template = WorkoutTemplate(created_at=now, **values)
                db.add(template)
                added_count += 1
                print(f"  Added {workout_type} {duration}m")
        
        # Commit all templates
        if added_count or updated_count or removed_count:
            db.commit()
            print(
                f"\nSuccessfully added {added_count}, updated {updated_count}, "
                f"and removed {removed_count} templates"
            )
        else:
            print("No new templates to add")
        
    except Exception as e:
        db.rollback()
        print(f"Error seeding templates: {e}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    seed_templates()
