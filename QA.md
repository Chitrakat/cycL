# Cyc.ly QA Interview Guide

## Purpose

This document summarizes the quality assurance findings, test coverage, fixes, and validation work completed for **Cyc.ly**, a cycling workout application that extracts structured workout information from YouTube videos and generates personalized workout sessions.

The project is a strong QA portfolio example because quality issues were found and addressed across the entire system:

- YouTube description and transcript extraction
- Workout classification
- Pattern analysis and template generation
- Workout scaling and personalization
- Validation and safety rules
- FastAPI endpoints
- SQLAlchemy database persistence
- Template and schema versioning
- React workout preview and live player
- Pause, resume, skip, completion, abandonment, and feedback events

The current generator is deterministic and explainable. It is not a machine-learning or AI-based generator.

## Project and QA Scope

### In scope

- Positive, exact, and realistic workout durations
- Workout structure and macro-arc progression
- All supported workout types
- Easy, medium, and hard difficulty levels
- Rider fitness levels
- Relative intensity, RPE, training zone, and cadence
- Missing, unknown, malformed, reversed, and out-of-range values
- YouTube extraction and transcript parsing
- Description/transcript deduplication
- Timeline gaps and overlaps
- Workout classification confidence
- Template construction and runtime selection
- Database persistence and rollback
- Legacy data compatibility
- API response shapes and malformed responses
- Frontend generation failures and retry behavior
- Live workout event tracking
- Frontend TypeScript and production build validation

### Out of scope

- Actual physiological studies or rider outcomes
- Automated browser testing when no browser test framework was present
- Clinical or medical safety certification
- Real-user load or performance testing
- Accessibility conformance certification

## QA Summary

The original implementation had quality gaps at every stage of the workout-generation pipeline:

1. Backend generation failures could be replaced by a synthetic frontend workout.
2. Difficulty could incorrectly change the rider's assumed FTP.
3. Hard workouts could begin too aggressively.
4. Easy workouts could have no meaningful peak.
5. Cadence could be reduced to one average RPM for the entire session.
6. RPE could be mistaken for a rider-specific FTP target.
7. Unrelated workout types could reuse the same generic structure.
8. Position-based median aggregation could create unrealistic interval profiles.
9. Misclassification could assign an incorrect workout type.
10. Missing values could be stored as misleading zero values.
11. Template versions could drift across JSON, database, and runtime code.
12. Validation could confirm basic shape while still allowing low-quality workouts.
13. Frontend and backend contracts could disagree about segment fields.
14. Invalid results could be persisted when validation was weak.

These risks were addressed through layered validation, explicit contracts, deterministic regression tests, and frontend/backend response checks.

## Quality Assurance Approach

### 1. Requirement and risk analysis

I identified quality risks from the current pipeline and the known target behavior:

- A generated workout must have an exact requested duration.
- Segments must have positive durations.
- Warmups must precede the main set.
- Cooldowns must follow the main set.
- Every workout type must have a recognizable structure.
- Easy, medium, and hard workouts must have increasing estimated training load.
- Recovery work must not exceed the safety threshold.
- Cadence ranges must be reversed correctly and remain physically plausible.
- Missing data must remain unknown rather than become a fabricated value.
- Unsupported workout type/duration combinations must fail explicitly.
- Stale templates must not be used.
- Invalid workouts must not be stored.

### 2. Test design

The tests combine several QA techniques:

- Positive and negative tests
- Boundary-value tests
- Equivalence-partition tests
- Matrix testing
- Golden-fixture testing
- Integration testing with an in-memory SQL database
- Legacy-data compatibility testing
- Contract and malformed-response testing
- Template migration and seeding validation

### 3. Layered validation

Validation was implemented at multiple boundaries rather than one final check:

1. Extraction validation
2. Template quality validation
3. Generated-workout schema validation
4. Safety validation
5. Workout structure validation
6. Difficulty realism validation
7. Database persistence validation
8. Frontend response normalization
9. Frontend build and TypeScript validation

## Major QA Findings and Fixes

### 1. Backend failures looked like successful workouts

**QA risk**

When the backend generation request failed, the frontend could create an ordinary-looking synthetic workout. This made network, database, template, validation, and generation failures difficult to distinguish from a successful ride.

**Fix**

- Removed normal fallback workout generation.
- Added actionable network and generation error messages.
- Added retry actions for generation and option loading.
- Added structured API error handling for template, validation, generation, and connectivity failures.
- Kept `VITE_API_BASE_URL` as the frontend API configuration.

**QA verification**

- The frontend validates API option responses and generated workout responses.
- Missing or malformed segments are rejected.
- Empty workout arrays are rejected.
- HTTP, network, unreadable JSON, and structured detail responses are handled through `ApiError`.

**Interview answer**

> I found a failure-design problem rather than only a data bug: a frontend fallback could hide backend failures and make invalid output look legitimate. I fixed this by removing the fallback and making API failures visible and retryable.

---

### 2. Workout difficulty changed rider physiology

**QA risk**

Easy, medium, and hard could be paired with beginner, intermediate, and advanced rider profiles. This caused workout difficulty to overwrite or simulate a rider's FTP. A rider's physiology and the selected workout difficulty are separate concepts.

**Fix**

- Removed rider FTP, watt targets, and watts persistence from generation.
- Separated difficulty from rider level.
- Used easy, medium, and hard policies to change work duration, repeat count, recovery, and relative target ranges.
- Used RPE and relative intensity instead of rider-specific watts.

**QA verification**

- Tested that easy, medium, and hard outputs contain no FTP or watts fields.
- Tested that estimated training load is strictly ordered: easy < medium < hard.
- Tested warmup intensity limits for beginner, intermediate, and advanced riders.
- Tested that no rider-specific power values are inserted into warmup segments.

**Interview answer**

> Difficulty and rider capability should not be conflated. I validated that hard is a workout-policy change, not a change to the rider's actual FTP, and that training load rises monotonically across difficulty settings.

---

### 3. Hard workouts could lack a proper warmup

**QA risk**

Hard and advanced sessions could start near main-set intensity or receive only a flat warmup. This was not only an unrealistic ride; it could be a safety concern.

**Fix**

- Required named warmup and activation phases.
- Added progressive warmup intensity.
- Clamped warmup and activation relative intensity to a reasonable range.
- Required warmup/activation segments to occur before the main set.
- Required a cooldown as the final segment.

**QA verification**

- Tests verify that the first role is warmup.
- Tests verify that the warmup is progressive.
- Tests verify that cooldown is the last role.
- Tests verify that invalid or missing structure is rejected.
- Tests verify that warmup intensity is clamped across fitness levels.

---

### 4. Easy workouts could be flat and have no peak

**QA risk**

Easy output could be a flat cycle of low- and medium-intensity intervals with no recognizable arc.

**Fix**

- Added a progressive easy/medium/hard macro-arc:

  ```text
  warmup -> activation -> main set -> peak -> recovery/taper -> cooldown
  ```

- Added a modest peak for easy workouts.
- Changed difficulty by repeat count, work duration, recovery, and relative load instead of removing all workout progression.

**QA verification**

- Golden and regression tests verify warmup, activation, main-set, peak, and cooldown roles.
- Tests verify exact target duration and no zero-duration segments.
- Tests verify that easy, medium, and hard estimated loads remain distinct.

---

### 5. Cadence was averaged across an entire workout

**QA risk**

A template-wide median RPM was applied to every interval. This removed useful differences between strength, endurance, recovery, power, and cadence-drill blocks.

**Fix**

- Added cadence ranges instead of only a single RPM value.
- Modeled cadence by workout phase and block.
- Preserved lower RPM for power work.
- Added alternating low/high-RPM cadence drills.
- Added relaxed recovery cadence.
- Used `null` for unknown cadence instead of `0`.

**QA verification**

- Cadence tests verify stable low/high-RPM drill roles.
- Power and Sweet Spot tests verify lower power-work cadence compared with Sweet Spot.
- The parser tests verify range parsing such as 80–90 RPM.
- Validation rejects reversed ranges and RPM outside 40–140.
- Frontend normalization treats legacy zero cadence as unknown.

**Interview answer**

> A cadence average hid workout identity. I validated cadence as block-aware data, with ranges, explicit unknown values, and type-specific policies.

---

### 6. RPE was treated as an FTP or watt target

**QA risk**

An instructor source such as `8/10` could be interpreted as 80% FTP or a rider-specific watt percentage. This conversion was not physiologically reliable across workout types.

**Fix**

- Kept RPE as perceived effort.
- Added separate `training_zone` and relative-intensity fields.
- Added target intensity ranges from 30% to 180%.
- Added `power_source` and source-confidence metadata.
- Removed FTP calculation from the personalizer.

**QA verification**

- Tests verify explicit relative-intensity ranges are preserved.
- Tests verify that output has no FTP or watt keys.
- Tests verify RPE is validated within 0–10.
- Tests verify invalid or missing display intensity values are rejected by the frontend.

---

### 7. Workout types reused incorrect structures

**QA risk**

Power and Cadence could delegate to unrelated planners, making their generated workouts indistinguishable from Sweet Spot or Zone 2.

**Fix**

- Added distinct policies for all six workout types:

  | Type | QA behavior |
  |---|---|
  | HIIT | Repeated high-intensity work with meaningful recovery and a final peak |
  | VO2max | Longer controlled high-aerobic work with substantial recovery |
  | Sweet Spot | Sustained sub-threshold work |
  | Zone 2 | Stable aerobic work with a modest peak |
  | Power | Short, higher-force, lower-cadence efforts |
  | Cadence | Alternating low/high-RPM drill blocks |

**QA verification**

- Regression tests cover every workout type.
- Power tests verify higher peak intensity and lower cadence than Sweet Spot.
- Cadence tests verify low/high drill roles.
- Golden fixtures verify type-specific role sequences.

---

### 8. Position-based median aggregation could invent a workout

**QA risk**

Combining work and recovery values position-by-position could produce an interval sequence that occurred in no source workout. It could also lose the source workout's real macro-arc.

**Fix**

- Replaced arbitrary position-based generation with named, repeatable blocks.
- Added block IDs and repetition numbers.
- Added progressive, activation, main-set, peak, recovery/taper, and cooldown roles.
- Compiled templates from reviewed workout records.
- Added exact duration reconciliation.

**QA verification**

- Interval-count tests verify that HIIT intervals remain in a reasonable 6–14 range.
- Standard-duration matrix tests verify 30-, 40-, and 60-minute scaling.
- Regression tests verify exact 20-, 30-, and 40-minute totals.
- Tests verify no zero-second or negative-duration segment.

---

### 9. Classification could mislabel a workout

**QA risk**

Fixed keyword priority could classify a title incorrectly. For example, generic words such as "intervals" could override a specific title such as "Sweet Spot Intervals."

**Fix**

- Added weighted title-first classification.
- Recorded classification confidence.
- Added an explicit unknown/needs-review state.
- Prevented weak categories from being forced onto ambiguous data.

**QA verification**

- Tests verify "Sweet Spot Intervals" is classified as Sweet Spot.
- Tests verify unknown titles/descriptions return "Unknown/Needs Review."
- Tests verify unknown classification is invalid.
- Tests verify malformed or out-of-range confidence is flagged.

---

### 10. Missing cadence was represented as zero

**QA risk**

Zero cadence could be interpreted as an actual 0-RPM value or could trigger template-wide substitution. It was not possible to distinguish unknown data from invalid data.

**Fix**

- Used `null` for unknown cadence.
- Kept zero as invalid for extracted records.
- Kept source text and inferred/explicit metadata.
- Validated cadence ranges independently.

**QA verification**

- Validator tests reject zero cadence values.
- Parser tests allow unknown cadence to remain `null`.
- Generator validation rejects implausible cadence outside the realistic range.

---

### 11. Template versions drifted

**QA risk**

Multiple template sources and old seed behavior could allow runtime generation to use outdated JSON or database templates.

**Fix**

- Made `data/templates/workout_templates.json` the canonical runtime artifact.
- Added schema v5 and template v5 version metadata.
- Added stale-template rejection.
- Made database seeding idempotent.
- Upserted only templates represented in the canonical artifact.
- Removed database rows not represented in the artifact.
- Rejected unsupported type/duration combinations instead of choosing a nearest template.

**QA verification**

- Tests verify a stale template artifact is rejected.
- Tests verify stale database versions are not selected.
- Tests verify duration mismatches are rejected.
- Tests verify legacy records can still be read.
- Tests verify repeated seeding behavior does not create duplicate templates.

**Interview answer**

> I tested migration and runtime compatibility together. A valid application should not silently switch to a similar but unapproved template.

---

### 12. Validation only checked basic shape

**QA risk**

Positive durations and a valid API payload did not prove that a workout was safe or useful. A session could have the right total duration but no peak, no cooldown, bad recovery, or an incorrect macro-arc.

**Fix**

- Split validation into schema, safety, structure, difficulty, and provenance layers.
- Added duration totals and positive-duration checks.
- Added reversed/intensity/cadence range checks.
- Added progressive warmup checks.
- Added warmup-before-main-set and main-set-before-cooldown checks.
- Added meaningful peak checks.
- Added recovery-intensity and recovery-work ratio checks.
- Added type-specific role checks.
- Added estimated-load monotonicity checks.
- Required template and generation provenance.
- Prevented invalid results from being persisted.

**QA verification**

- Validator tests reject non-positive segment durations.
- Validator tests reject missing warmups and cooldowns.
- Service tests reject duration mismatch before persistence.
- Service tests prevent stale templates from persisting generated workouts.
- Service tests verify that valid workouts create exactly one database row.

---

### 13. Frontend/backend contracts could disagree

**QA risk**

The frontend might receive legacy or malformed fields, or segment metadata might have a new or missing shape.

**Fix**

- Added frontend normalization for current and legacy segment fields.
- Validated positive IDs, durations, fitness profiles, RPE, ranges, repetition, block metadata, and confidence.
- Validated workout type and duration option payloads.
- Added exact template lookup instead of nearest-match lookup.
- Preserved legacy reads in the backend.

**QA verification**

- Integration tests verify legacy generated segments are read into the current schema.
- Frontend normalization rejects malformed, empty, reversed, or unknown numeric data.
- API error handling exposes structured server detail when available.

---

### 14. Invalid generation could reach the database

**QA risk**

A technically generated workout could be persisted even if a segment became zero or a template/duration pair was mismatched.

**Fix**

- Added strict generator mode.
- Added explicit non-positive segment checks in the service.
- Added service-level rollback behavior.
- Added duration mismatch checks before persistence.
- Added stale-template checks before generation.
- Added exactly-one-record persistence behavior for valid workouts.

**QA verification**

- Tests verify invalid duration mismatch persists zero rows.
- Tests verify stale-template generation persists zero rows.
- Tests verify valid versioned workouts persist one row.
- Tests verify event history and feedback are stored against the valid workout.

## YouTube Extraction QA

### Extraction risks found

- Multiple timestamp formats
- Natural-language durations
- Duration ranges
- Cadence ranges
- Approximate cadence wording
- Missing cadence and RPE
- Repeated description/transcript events
- Timeline gaps
- Timeline overlaps
- Missing video metadata
- Generic workout categories
- Misleading placeholder values

### Extraction validation implemented

- Supports `MM:SS`, `H:MM:SS`, timestamp ranges, decimals, and natural-language durations.
- Supports ranges such as 30–60 seconds.
- Supports ranges such as 80–90 RPM.
- Keeps unknown cadence and RPE as `null`.
- Preserves source text and parser version.
- Merges description and transcript events.
- Deduplicates contained or duplicate events.
- Records source type as description, transcript, or description+transcript.
- Calculates timeline gaps, overlaps, covered seconds, and coverage ratio.
- Returns `Unknown/Needs Review` rather than forcing an ambiguous category.

### Extraction test cases

| Test case | Expected result |
|---|---|
| `00:00`, `01:30`, and `1:00:00` timestamps | Parsed in seconds and in the required display format |
| `1.5 minutes` | Duration is 90 seconds |
| `30–60 seconds` | Minimum and maximum duration are both preserved |
| `80-90 rpm` | Cadence minimum is 80 and maximum is 90 |
| Missing cadence | Cadence remains `null` |
| Transcript interval spanning repeated text | Duplicate text is merged into one meaningful interval |
| Description and transcript events overlap | Source and workout metadata are merged correctly |
| Contained transcript event | Duplicate event is removed |
| Description coverage from 0–60 and 120–180 on a 180-second ride | Gap is 60 seconds and coverage is 2/3 |
| Overlapping 1:30–3:00 and 1:30–3:00 events | Overlap is calculated correctly |
| Sweet Spot title with generic interval description | Sweet Spot is preferred with confidence |
| Saturday ride with fun-focused description | Workout type becomes unknown and needs review |
| Unknown workout category | Validation fails |
| Invalid RPE | Validation fails |
| Invalid cadence range | Validation fails |
| Invalid timeline coverage ratio | Validation fails |

## Generated Workout Validation Matrix

| Validation area | Valid behavior | Invalid behavior |
|---|---|---|
| Segment duration | Positive integer | Zero, negative, non-numeric, or missing |
| Workout duration | Sum equals requested duration | Any mismatch |
| Warmup | First, progressive, and before main set | Missing or after main set |
| Cooldown | Final segment after main set | Missing or before main set |
| Main set | Present and type appropriate | Missing |
| Peak | Meaningful relative peak | No progression |
| Recovery | Intensity at or below allowed limit | Too intense |
| HIIT/VO2max recovery | Adequate ratio to work | Insufficient recovery |
| Cadence | 40–140 RPM and ordered range | Reversed or unrealistic range |
| Intensity range | 30–180 and ordered | Reversed or out-of-range |
| RPE | 0–10 | Negative or above 10 |
| Difficulty | Easy < medium < hard load | Flat or reversed load |
| FTP/watts | Not required or persisted | Rider-specific values invented |
| Template | Exact type/duration match | Nearest, stale, or missing template |
| Provenance | Template/generation/schema versions present | Missing version data |
| Database persistence | Valid result persisted once | Invalid result rejected or rolled back |

## Test Inventory

The repository contains Python tests for extraction, analysis, generation, validation, template management, and database integration.

| Test file | Primary QA responsibility |
|---|---|
| `tests/test_extractor_phase2.py` | Description/transcript parsing, ranges, merging, timeline analysis, classification, and extraction validation |
| `tests/test_pattern_analyzer.py` | Median/bounded interval counts, missing-zone review, standard-duration filtering, and template review |
| `tests/test_scaler.py` | Type scaling, duration reconciliation, recovery caps, workout arcs, and duration matrices |
| `tests/test_personalizer.py` | Relative intensity, warmup clamp, and removal of rider-specific watt/FTP values |
| `tests/test_validator.py` | Positive duration, exact duration, complete macro-arc, and missing structure |
| `tests/test_workout_generator_regression.py` | Six workout types, golden fixtures, difficulty load, FTP removal, cadence drills, and exact template matching |
| `tests/test_workout_service_integration.py` | Persistence, legacy read compatibility, duration mismatch, stale template rejection, and event storage |
| `tests/test_template_manager.py` | Canonical artifact loading and stale artifact rejection |
| `tests/conftest.py` | Shared test setup |

No dedicated React/Jest/Vitest browser test suite was present in the repository. Frontend behavior was validated through TypeScript contract normalization and a production Vite build.

## Current Verification Results

Commands run during this review:

```bash
python3 -m pytest -q
cd frontend
npm run build
```

Current results:

- **Python:** 36 tests passed
- **Frontend:** TypeScript and Vite production build passed
- **Build output:** 2045 frontend modules transformed successfully

The frontend build produced Rollup and bundle-size warnings, but completed successfully. The bundle-size warning is a performance optimization opportunity rather than a current build failure.

## Defect Severity Examples

| Severity | Example |
|---|---|
| Critical | Backend failure creates a visually valid synthetic workout |
| Critical | Invalid workout is persisted in the database |
| Critical | Stale template is used for generation |
| High | Difficulty changes rider FTP |
| High | Hard workout omits or flatens warmup |
| High | Missing cadence becomes zero |
| High | Different workout types generate the same structure |
| High | RPE is converted to FTP percentage |
| Medium | Easy workout has no relative peak |
| Medium | Duration mismatch is not reconciled exactly |
| Medium | Template/drifted artifact is loaded |
| Medium | Timeline gaps or overlaps are hidden |
| Low | Source confidence or inference metadata is not visible |

## Interview Talking Points

### What did you identify?

> I found quality risks throughout the full workout pipeline: extraction, classification, aggregation, generation, validation, persistence, API contracts, and frontend failure handling.

### What was the most important QA bug?

> The frontend could hide a backend failure by generating and displaying a synthetic workout. That was misleading because a user could reasonably believe the workout came from the validated backend pipeline.

### How did you prevent invalid workouts?

> I validated exact duration, positive segment duration, workout structure, cadence and intensity ranges, recovery, workout type, macro-arc, provenance, and template compatibility before database persistence.

### How did you test extraction?

> I created parser tests for multiple timestamp formats, natural-language durations, range values, transcript merging, duplicate removal, timeline gaps, overlaps, classification confidence, and unknown values.

### How did you test generation?

> I used unit tests for individual rules, regression tests for all workout types, golden role fixtures, a duration matrix, database integration tests, and stale-template/legacy compatibility tests.

### How did you test easy, medium, and hard?

> I verified that estimated load increased in the correct order and that no FTP or watt values were invented.

### What is the difference between RPE and relative intensity?

> RPE is perceived effort, while relative intensity is a target range. RPE should not be converted into watts or rider FTP without a validated rider power profile.

### What would you improve next?

> I would add API tests, a frontend browser test suite, a larger YouTube extraction corpus, real user feedback calibration, performance testing, and CI checks that run tests and builds on every change.

## Recommended Future QA Improvements

1. Add FastAPI TestClient coverage for every endpoint.
2. Add frontend component and browser tests.
3. Add automated network-failure tests.
4. Test malformed API responses for every frontend payload type.
5. Add an extraction corpus from many real YouTube descriptions and transcripts.
6. Track parser false-positive and false-negative rates.
7. Add misclassification regression fixtures.
8. Add golden fixtures for 20-, 30-, 40-, and 60-minute workouts across all types.
9. Add property-based testing for arbitrary valid and invalid ranges.
10. Add CI to run Python tests and the frontend build on pull requests.
11. Add database migration tests.
12. Add accessibility checks for modal dialogs, settings, controls, and workout feedback.
13. Add mobile and desktop UI testing.
14. Add monitoring for generation errors, template failures, API latency, and event persistence failures.
15. Compare post-workout difficulty feedback against the selected difficulty.
16. Measure completion, abandonment, skip, resume, and pause behavior.

## Key QA Metrics

### Technical metrics

- 36 automated Python tests passing
- 100% positive segment duration coverage in regression validation
- Exact workout-duration validation
- Stale-template rejection
- Invalid result persistence prevention
- Legacy persisted-workout read compatibility

### Workout-quality metrics

- Progressive warmup
- Meaningful main set and peak
- Cooldown as final phase
- Easy/medium/hard monotonic load
- Workout-type-specific structures
- Realistic and reversible cadence ranges
- Adequate high-intensity recovery

### User-experience metrics to collect

- Completion rate
- Abandonment rate
- Skip frequency
- Pause and resume frequency
- Too easy/just right/too hard feedback
- Generation retry success
- Template-not-found frequency
- API and network error frequency

## Relevant Repository Files

- [Workout interview guide](./WORKOUT_GENERATION_INTERVIEW.md)
- [Improvement plan and audit findings](./WORKOUT_GENERATION_IMPROVEMENT_PLAN.md)
- [Description/transcript parser](./src/cycling_workout_extractor/parser.py)
- [Workout classifier](./src/cycling_workout_extractor/classifier.py)
- [Extraction validator](./src/cycling_workout_extractor/validator.py)
- [Pattern analyzer](./src/generators/pattern_analyzer.py)
- [Workout generator](./src/generators/workout_generator.py)
- [Generated-workout validator](./src/generators/validator.py)
- [Workout service](./backend/app/services/workout_service.py)
- [Workout API](./backend/app/api/v1/endpoints/workouts.py)
- [Frontend API contract](./frontend/src/lib/api.ts)
- [Live workout player](./frontend/src/components/WorkoutScreen.tsx)
- [Workout preview modal](./frontend/src/components/GenerateWorkoutModal.tsx)
- [App event handling](./frontend/src/App.tsx)

## Concise Interview Closing

> I approached Cyc.ly as a quality engineer would approach a data-heavy, end-to-end application. I traced risks from YouTube extraction through template creation, workout generation, API persistence, and the live React experience. I converted findings into validation rules and automated regression tests, and I made failures visible instead of hiding them behind synthetic fallback output.
