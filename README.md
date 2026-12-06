# cycL

## Workout generation

Workout generation uses versioned type-specific planners rather than position-based
interval medians. Each generated segment carries:

- a named phase and repeatable block identifier
- positive duration, RPE, training zone, and relative intensity range
- cadence ranges calculated by workout type and phase, with no rider FTP input
- template, schema, generation, and source provenance

Templates are compiled explicitly from reviewed workout records. Runtime startup
does not regenerate or select stale artifacts.

```bash
# Rebuild the single canonical template artifact
python backend/scripts/rebuild_templates_v2.py

# Upsert templates idempotently into the configured database
python -m app.scripts.seed_templates
```

Run backend commands from `backend/` (with `backend/requirements.txt` installed)
and frontend commands from `frontend/`. Set `VITE_API_BASE_URL` when the API is
not available at `http://localhost:8000/api/v1`.

Rider FTP and watts are not part of generation. Easy, medium, or hard changes
work duration, repeat count, recovery, and relative target range. Backend
generation rejects unsupported type/duration combinations,
non-positive segments, stale templates, and invalid workout arcs.

## Verification

```bash
python -m pytest -q
cd frontend && npm run build
```