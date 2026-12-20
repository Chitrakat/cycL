# Cyc.ly QA Summary

## Project

Cyc.ly extracts cycling workouts from YouTube descriptions and transcripts, converts source data into templates, generates workouts, and provides a React preview and live workout player.

The QA work covered extraction, classification, workout generation, validation, database persistence, API responses, and frontend behavior.

## QA Changes I Identified

| Issue caught | Change made | Why the change mattered |
|---|---|---|
| Backend generation failures could be replaced by a synthetic frontend workout | Removed the fallback and added visible API errors plus retry actions | Prevented invalid or failed generation from appearing like a real workout |
| Difficulty could change the rider's assumed FTP | Separated rider fitness from workout difficulty and removed FTP/watt generation | Difficulty should change training load, not a rider's physiology |
| Hard workouts could start too aggressively or have a weak warmup | Added progressive warmups and required warmup/activation before the main set | Improved workout structure and reduced unrealistic or unsafe starts |
| Easy workouts could have no meaningful peak | Added easy/medium/hard workout arcs with a warmup, main set, peak, taper, and cooldown | Kept easy rides progressive instead of flat |
| Cadence used one averaged RPM for an entire workout | Added block-aware cadence ranges and allowed unknown cadence to remain `null` | Preserved important differences between strength, endurance, recovery, and cadence drills |
| RPE was treated as an FTP or watt target | Separated RPE, training zone, relative intensity, and source metadata | Prevented subjective effort ratings from becoming inaccurate rider-specific targets |
| Power, Cadence, and other types reused the wrong workout structures | Added distinct policies for HIIT, VO2max, Sweet Spot, Zone 2, Power, and Cadence | Ensured different workout goals produce meaningfully different interval patterns |
| Position-based median templates could create interval profiles that never existed | Added named blocks, repetition metadata, macro-arcs, and exact duration reconciliation | Prevented arbitrary interval sequences and preserved workout structure |
| Classification could mislabel a workout | Added title-first weighted scoring, confidence, and an unknown/needs-review state | Avoided forcing a specific category onto ambiguous source data |
| Missing cadence could become a false zero value | Changed unknown cadence to `null` and rejected actual zero or reversed values | Distinguished missing information from invalid information |
| Template versions and database data could drift | Made a canonical versioned template artifact, added stale-version rejection, and made database seeding idempotent | Prevented generation with outdated or unsupported templates |
| Validation only checked basic data shape | Added schema, safety, structure, difficulty, realism, and provenance checks | Prevented a technically complete but unsafe or low-quality workout from passing |
| Invalid workouts could be persisted | Added strict generation checks and rollback behavior | Ensured zero-duration, mismatched, stale, or invalid workouts were not stored |
| Frontend and backend could use incompatible segment fields | Added frontend response normalization and validation for current and legacy fields | Caught malformed API data and made the UI contract consistent |
| Pause, skip, completion, abandonment, and feedback behavior could be lost | Added workout event persistence for session activity and difficulty feedback | Created data for future workout calibration and QA analysis |

## Visual and UI Changes QA

| Visual change made | QA consideration | User impact |
|---|---|---|
| Redesigned the home screen with a full-screen animated hero canvas | Verified separate desktop and portrait/mobile p5 sketches are selected based on viewport and orientation | Provides a device-appropriate visual experience instead of stretching one design across screen sizes |
| Added top and bottom gradient overlays to the home screen | Checked that the overlays improve text contrast and do not block navigation or primary actions | Keeps the headline, supporting copy, navigation, and workout controls readable over the animated background |
| Redesigned the workout preview into a profile of effort bars | Verified that each bar reflects phase duration and intensity and that users can inspect each phase | Makes the workout's arc easier to understand before starting |
| Added workout preview details for duration, phase, intensity, and cadence | Checked that missing values are shown as unavailable instead of fabricated | Gives riders clear, honest information about each segment |
| Added multiple live circle styles, including concentric, beat, tick, and combined designs | Verified that circle selection persists and that every style receives the same workout state | Lets users customize the live-player visual without changing workout behavior |
| Added a display settings panel to the live workout | Checked panel open/close behavior, outside-click and Escape dismissal, and selected-style indication | Provides a compact customization control that does not interrupt the session |
| Redesigned the live workout with large circular progress, current and remaining timers, phase details, and next-phase information | Verified that elapsed time, segment position, remaining time, and current intensity stay synchronized | Makes the active phase and overall workout progress easier to follow |
| Added pause, resume, hold-to-skip, and hold-to-stop controls | Checked that pause stops progress, resume restarts it, skip advances by the intended duration, and stop records abandonment | Gives riders clear session controls and records their workout actions |
| Added completion feedback for too easy, just right, and too hard | Verified feedback is sent with elapsed time and the session can close after submission | Collects difficulty calibration data for future improvements |
| Added visible error and retry states for API and workout events | Verified errors are announced visibly and do not silently replace failed backend behavior | Prevents network, generation, or event failures from being hidden |
| Improved desktop, portrait, and narrow-mobile layouts | Verified the live player switches from a two-column layout to a stacked layout and scales circles and controls | Keeps the workout player usable across phones and larger screens |
| Added safe-area and viewport handling for mobile devices | Checked full-viewport sizing and content padding for notches, status bars, and device orientation | Prevents important controls or content from being clipped on mobile |
| Added reduced-motion handling for CSS transitions | Verified that specified visual transitions are disabled for users who prefer reduced motion | Improves accessibility and user comfort |

## YouTube Extraction QA

I caught and addressed extraction issues for:

- `MM:SS` and `H:MM:SS` timestamps
- Timestamp ranges
- Natural-language durations
- Duration ranges such as 30–60 seconds
- Cadence ranges such as 80–90 RPM
- Approximate or missing cadence and RPE values
- Duplicate description and transcript events
- Timeline gaps and overlaps
- Weak or ambiguous workout classification
- Missing required source metadata

Validation changes included:

- Preserving unknown cadence and RPE as `null`
- Preserving source text and parser version
- Merging description and transcript events
- Calculating timeline coverage, gaps, and overlaps
- Returning unknown workout type instead of guessing
- Rejecting negative duration, invalid RPE, reversed cadence ranges, and invalid timeline coverage

## Workout Generation QA

The generated workout contract was strengthened to verify:

- Segment durations are positive
- Total duration exactly matches the requested duration
- Warmups are progressive and occur before the main set
- A cooldown is the final segment
- A meaningful peak exists
- Recovery intensity is within reasonable limits
- High-intensity work has adequate recovery
- Cadence ranges are ordered and physically plausible
- Intensity ranges are ordered and realistic
- Easy, medium, and hard training load increases correctly
- Type-specific roles match the selected workout type
- Template, generation, schema, and source versions are preserved
- Invalid workouts are rejected before database persistence

## Test Coverage

The automated Python test suite covers:

- Timestamp, duration, transcript, merging, and classification parsing
- Timeline gaps and overlaps
- Missing or unknown extracted values
- Interval counts and standard-duration scaling
- All six workout types
- Golden workout role fixtures
- Warmup, cooldown, peak, and workout structure
- Easy/medium/hard load ordering
- No FTP or watt values in generation
- Cadence and relative-intensity ranges
- Stale templates and duration mismatches
- Legacy database segment compatibility
- Valid workout persistence and event feedback

## Verification

| Check | Result |
|---|---|
| Python test suite | 36 tests passed |
| Frontend build | TypeScript and Vite production build passed |
| Frontend module build | 2045 modules transformed successfully |
| Template persistence | Valid workouts persisted once; invalid/stale results rejected |

## Interview Talking Points

### Most important QA finding

The frontend could hide a backend failure by creating and displaying a synthetic workout. I changed this so failed generation is clearly reported and retryable.

### Biggest workout-quality change

I moved the system beyond basic interval counts and duration checks to validate the complete workout arc, safety, workload, cadence, workout type, and provenance.

### What I would add next

- FastAPI endpoint tests
- React component and browser tests
- Malformed API-response tests
- A larger real YouTube extraction corpus
- Property-based testing for ranges and boundaries
- CI test and build checks
- Database migration tests
- Accessibility and mobile testing
- Completion, abandonment, skip, pause, and feedback metrics
