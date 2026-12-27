# Cyc.ly Agent Guide

## Purpose

Cyc.ly is a cycling workout planning application. It lets a rider choose a
workout duration, workout type, rider level, and intensity, generates a
structured workout through the Python backend, previews it as a workout
profile, and starts a live timer-based workout.

The core product is the ride workflow:

1. The home screen presents the product and opens the workout generator.
2. The generator prepares a workout and previews its phases.
3. The live workout screen shows the current phase, cadence, FTP targets,
   remaining time, controls, and profile timeline.
4. The About view explains what Cyc.ly is, how it is made, and why it exists.

## Repository Structure

- `frontend/`: React, TypeScript, Tailwind, Vite web application.
- `backend/`: FastAPI API and SQLAlchemy database code.
- `src/generators/`: Existing workout-generation logic and rules.
- `src/cycling_workout_extractor/`: Existing workout extraction and processing
  code.
- `data/` and `workouts/`: Workout source, processed, generated, and template
  data.
- `tests/`: Python regression and integration tests.
- `BACKEND_SETUP.txt`: Short local backend setup and troubleshooting guide.

## Local Development

From the repository root:

```bash
# Backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API health endpoint is `http://127.0.0.1:8000/health`; Swagger is at
`http://127.0.0.1:8000/docs`.

The backend uses local SQLite under `backend/cycl.db` unless `DATABASE_URL`
is configured. Startup initializes and seeds the database as needed.

For one command from the repository root, use:

```bash
python3 scripts/run_backend.py
```

This script creates `.venv` if missing, installs `backend/requirements.txt`,
and starts Uvicorn. Use `python3 scripts/run_backend.py --skip-install` after
dependencies are already installed.

In another terminal, start the frontend:

```bash
cd frontend
npm install
npm run dev
```

Vite runs at `http://localhost:5173` and proxies `/api` to
`http://localhost:8000`. If a direct API base is needed, set:

```bash
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

If the backend is unavailable, the generator reports a workout-service
connection error. If a service is reachable but returns an HTTP 500, inspect
the backend terminal and the `/health` endpoint.

## Verification

Run the smallest relevant check before completing frontend or backend changes:

```bash
npm --prefix frontend run build
python -m pytest -q
git diff --check
```

The root README also documents template rebuilding and verification. Backend
commands that seed or rebuild templates should be run only when intentionally
changing generation data, not as a routine frontend build step.

## Starting Point and Product Direction

Cyc.ly began as a conventional landing/dashboard-style interface with a
card-heavy layout, global bottom navigation, native form controls, and separate
launch panels. The redesign changed the presentation surfaces while retaining
the existing workout engine and live-workout behavior.

The current direction is deliberately restrained:

- Black is the primary background.
- Neutral dark gray is used sparingly for surfaces.
- Green, orange, and red represent the product accents and zone families.
- Orange is not used for selected generator controls or the generator Start
  button.
- Text is high-contrast and UI chrome is plain rather than card-decorative.

Do not reintroduce:

- Card-inside-card nesting.
- Orange tracked uppercase eyebrow labels.
- Yellow Medium state or pill accents.
- Random stack/date/dashboard pills.
- The old launch-panel or project-story marketing structure on the home page.
- Bottom navigation on home or About screens.

## Visual and Typographic Rules

Fonts are loaded from Google Fonts:

- Montserrat: logo, buttons, headings, labels, and UI chrome.
- Manjari: supporting copy and paragraph text.
- IBM Plex Mono: numeric displays only.

Numbers in timers, FTP values, cadence, durations, minutes, percentages, and
phase counts use the `Num` component or `.num` class and
`font-variant-numeric: tabular-nums`.

Supporting copy should use Manjari weights 400 or 700, not Manjari 100.

Use visible keyboard focus rings. Maintain at least 4.5:1 contrast for body
text and 44px minimum touch targets.

Tailwind family names are:

- `font-sans`: Montserrat
- `font-body`: Manjari
- `font-mono`: IBM Plex Mono

The exact font families are also registered in
`frontend/tailwind.config.ts`.

## Home Screen

The home screen is the product view and should remain full viewport.

- Transparent top bar over the canvas.
- Left: plain `cyc.ly` wordmark.
- Right: About, then a quieter Resume workout outlined pill when an active
  workout exists, then a solid white Generate Workout pill.
- The top-bar items stay on one row, including narrow screens.
- Text is centered over the p5 canvas.
- Main headline: `Your ride, already planned.`
- Supporting copy: `Pick a length, a workout type and start riding.`

Editable hero/About copy is in `frontend/src/content/home.ts`.

The About view is a separate screen, opened from the top bar. It contains three
plain paragraphs and one plain stack line. It has no cards or nested surfaces.

## Hero Sketch

The live hero implementation is in
`frontend/src/sketches/hero2.ts`, with mounting and teardown in
`frontend/src/components/HeroCanvas.tsx`.

Portrait and narrow mobile viewports use
`frontend/src/sketches/hero2Mobile.ts`. It preserves the same visual family
but renders more filled circles on a wrapped tangent path so trails remain
visible through the center without the desktop sketch's sharper off-canvas
jumps.

The current sketch is based on the original chaotic p5 design: a field of
circles moves according to sine/tangent motion and changing angle values. It
uses black trails and the existing green, orange, and red colors. All sketch
values that may need replacement or tuning belong in the config object at the
top of `hero2.ts`.

The sketch must remain in p5 instance mode. It must:

- Use a ref'd React mount point.
- Call `p.remove()` on unmount.
- Cap `pixelDensity` at 2.
- Handle window resize.
- Stop drawing when the tab is hidden.
- Render one static frame for `prefers-reduced-motion`.
- Keep pointer events disabled.
- Avoid blocking top-bar controls.

There is also an earlier `frontend/src/sketches/hero.ts`; the active renderer
currently imported by `HeroCanvas.tsx` is `hero2.ts`. Preserve this distinction
unless a request explicitly asks to replace or consolidate sketches.

`frontend/landing.js` is a reference artifact for the original visual behavior
and should not be treated as the React implementation.

## Workout Generator

The generator is a modal/sheet component in
`frontend/src/components/GenerateWorkoutModal.tsx`.

Current layout requirements:

- Fixed header with title and Close.
- One scrollable body.
- Fixed footer with a 52px full-width Start Workout button.
- 100dvh on narrow screens.
- Centered and approximately 560px wide on desktop.
- No nested scroll regions.

Controls use the shared `ButtonGroup` component:

- Duration presets.
- Workout types.
- Rider level.
- Intensity: Easy, Medium, Hard.

Selected segmented buttons use green. Unselected buttons use neutral dark gray.
There is no reroll control and no native select or arrow steppers.

Selections are coordinated by effort tone:

- Green: 20-minute and shorter selections, recovery/zone/cadence types,
  beginner, easy.
- Orange: 30-minute selections, Power/Sweet Spot types, intermediate,
  and medium.
- Red: 40-minute selections, advanced rider level.
- Purple: 60-minute selections and hard intensity.

When previewing a workout, the sheet becomes full-screen and the profile uses
equal-width phase bars. The preview header reads `Ready to Ride | workout type`
and uses the live-screen back/close icon on the left.

Workout previews are cached in memory in `App.tsx` by duration, workout type,
rider level, and intensity. Returning to options and selecting the same
combination restores the cached preview without another generation request.
Stopping or completing a workout clears the preview state and reopening the
generator starts in the options view.

The initial Generate button stays orange. Generating replaces the settings sheet
with a full-screen equal-width phase preview; the final Start Workout action is
green.

The reusable profile chart is `WorkoutProfile` in
`frontend/src/components/WorkoutProfile.tsx`. It is also intended for reuse on
the live workout screen.

The profile shows:

- Total time.
- Phase count.
- Average FTP.
- Proportional-duration bars.
- FTP-derived or existing-zone bar colors.
- A first/default phase readout.
- Hover, tap, and keyboard readouts.

## Zone and Profile Rules

When a segment already has `displayZone`, the profile utility in
`frontend/src/lib/workoutProfile.ts` maps it into five profile zones:

- Levels 1–2: zone 1.
- Levels 3–4: zone 2.
- Levels 5–6: zone 3.
- Levels 7–8: zone 4.
- Levels 9–10: zone 5.

If `displayZone` is absent, derive the zone in this one utility from FTP
midpoint:

- 60% or below: zone 1.
- Above 60 through 75: zone 2.
- Above 75 through 90: zone 3.
- Above 90 through 105: zone 4.
- Above 105: zone 5.

If no FTP range exists, the midpoint utility defaults to 55 for display purposes.

Do not duplicate zone derivation in components. Correct zone logic in
`workoutProfile.ts` and retain existing segment fields.

## Live Workout Screen

The live workout implementation is
`frontend/src/components/WorkoutScreen.tsx`. It is a different screen from the
home/About/generator and has deliberate active-workout behavior.

Recent live-screen changes include:

- A redesigned full-screen layout.
- Current phase and total remaining timers.
- Cadence target and range display.
- FTP, RPE/training zone, and confidence information.
- Hold-to-stop control; the workout screen intentionally has no back action.
- Hold-to-skip behavior.
- A reusable workout profile/timeline.
- Circle-style customization with `Concentric + Tick` (the default original display),
  `Minimal Beat` (the single outlined pulsing ring), `Concentric Beat + Tick`
  (the concentric display with a beat at each 12-o'clock tick crossing), and
  `Minimal Beat + Tick` (the pulsing ring with cadence-accurate rotating ticks).
- Mobile live workout uses an icon-only Pause/Skip/Stop row, retains the phase
  and total timers, and uses a sliding phase timeline that keeps the active
  marker centered before moving it toward the right near completion.
- Workout zones use only four exact colors: 1–3 `#5EAA12`, 4–5 `#FF8D28`,
  6–8 `#FF383C`, and 9–10 `#CF00B4`.
- Slightly expanded live timer leading and fixed line-height/letter-spacing.

Bottom navigation is only rendered with the live workout screen. It is not
rendered on Home or About.

Returning to home while a workout is active pauses it and shows Resume workout.
Stopping an active workout clears the active session.

Do not refactor or redesign the live-workout timer state machine unless a request
explicitly includes it. Preserve elapsed time, pause, skip, abandon, complete,
feedback, and active-session behavior.

## Protected Scope

Do not change these areas unless the user explicitly asks:

- Workout generation logic.
- Data models.
- API payload shape.
- Segment normalization.
- Template selection.
- Live workout elapsed-time and completion logic.
- Workout database schema.
- Existing backend endpoint contracts.

Allowed high-level redesign scope is presentation:

- React components.
- CSS and Tailwind presentation.
- Fonts and colors.
- Generator layout and controls.
- Profile presentation.
- Hero rendering.
- Navigation rendering and active-state UX.

Keep changes surgical. Prefer existing components and CSS patterns. Do not
silently redesign unrelated pages or change backend behavior to fix a UI issue.

## Current Implementation State

Completed UI work:

- Replaced the landing/dashboard composition with the full-viewport product home.
- Added an isolated p5 hero canvas.
- Replaced the old card-heavy About material with a short separate About view.
- Added Montserrat, Manjari, IBM Plex Mono numeric handling, neutral surfaces,
  focus rings, and 44px button targets.
- Replaced the generator native controls and steppers with segmented groups.
- Added the reusable `WorkoutProfile`.
- Added `Resume workout` behavior for an active session.
- Removed bottom navigation from Home/About.
- Switched generator selected states and Start Workout to green.
- Kept green/orange/red in the hero and updated the hero to a chaotic p5
  circle/trail implementation.
- Changed the profile “Effort” heading to Manjari 700.
- Increased the live timer leading slightly from 0.88 to 0.95.
- Added local backend setup documentation.

Build status: the frontend production build is expected to pass with
`npm --prefix frontend run build`.
