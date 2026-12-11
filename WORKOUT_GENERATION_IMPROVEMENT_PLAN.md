# Cyc.ly Workout Generation: Issues and Multi-Phase Improvement Plan

## Phase 11: Hard / Advanced Rider Progression and Clean Segment Timing

### Objective

Make advanced and hard rides genuinely more demanding without changing rider FTP, and make generated set durations visually and mechanically clean.

### Hard + Advanced Policy

Difficulty and rider level should remain separate controls. A hard workout is a
hard workout for a rider at any supported level; an advanced rider receives
advanced defaults rather than a fake FTP change.

Recommended policy:

| Dimension | Easy | Medium | Hard | Advanced adjustment |
|---|---:|---:|---:|---:|
| Warmup | 8–12 minutes | 10–15 minutes | 12–18 minutes | Add one primer |
| High-intensity work | 12–25% | 25–40% | 40–55% | +5–10% of work time |
| Peak FTP target | 95–105% | 105–115% | 115–125% | +3–5 percentage points |
| Recovery ratio | 1:1 or higher | 1:1 | 1:2 recovery/work | 10–20% less recovery only when structure permits |
| Repeat count | 1–3 | 3–5 | 5–8 | Add one repeat maximum |
| Cadence | Stable | Type-specific | Type-specific with purposeful transitions | Permit a controlled low/high-RPM split |

Rules:

1. Never begin a hard or advanced workout at full main-set intensity.
2. Use a progressive warmup, activation, main set, peak, taper/recovery, and cooldown.
3. Keep rider FTP stable across easy, medium, and hard requests.
4. Use intensity ranges rather than a single percentage.
5. Add difficulty by repeat count or work duration before raising the FTP peak.
6. Protect recovery after the highest efforts.
7. Apply an even stronger hard/advanced policy only to workout types that support it:
   - HIIT: repeated high-intensity efforts
   - VO2max: shorter controlled aerobic peaks
   - Power: lower-RPM force efforts
   - Cadence: deliberate fast/slow cadence drills
   - Sweet Spot: sustained threshold blocks
   - Zone 2: remain predominantly stable and long even under hard rider settings

### Clean Set Timing

Every public segment duration should end in `0` or `5` seconds. The UI should
never show values such as `1:43`, `1:26`, or unrelated odd seconds.

Recommended rounding policy:

```text
1. Generate or derive a requested duration.
2. Round each work and recovery duration to the nearest 5 seconds.
3. Preserve the exact total workout duration as the final reconciliation target.
4. Adjust only warmup/cooldown or neutral recovery segments for the final delta.
5. Re-round every reconciled segment to 5-second increments.
6. Reject or correct a generated segment whose final seconds are not 0 or 5.
```

Work durations should remain in recognizable patterns:

- Short efforts: 15, 20, 25, 30, 40, 45, 60 seconds
- Medium efforts: 90, 120, 180, 240 seconds
- Recovery: 30, 45, 60, 75, 90, 120, 180 seconds
- Warmup/cooldown: 5-minute multiples when possible

Do not increase the requested workout duration merely to absorb rounding. If
rounding changes total duration, reconcile from an existing adjustable recovery
or cooldown block, then validate the final exact target.

## Purpose

This document explains the current workout-generation pipeline, the main quality problems found in the repository, and the recommended order of implementation changes.

## Executive Summary

Cyc.ly is currently a **deterministic, template-based cycling workout generator**. It extracts workouts from YouTube data, compresses them into templates, scales a selected template, applies simple FTP and fitness adjustments, validates the result, and serves it through a FastAPI/React application.

The quality problems are not caused by one formula. They appear throughout the pipeline:

- Incomplete and inconsistent extraction
- Misclassification of workout type
- Loss of cadence and workout structure during aggregation
- Confusion between difficulty, fitness, FTP, and perceived effort
- Reuse of unrelated workout structures
- Weak workout-shape validation
- Multiple inconsistent template versions
- Frontend fallback output that can conceal backend failure

The highest-priority correction is:

```text
Standardize the data and error contract first,
then rebuild generation around explicit workout blocks,
then add stronger personalization and validation.
```

## Current Pipeline

```text
YouTube playlist
    ↓
Video metadata
    ↓
Description/transcript parser
    ↓
Workout records
    ↓
Pattern analyzer
    ↓
Templates
    ↓
Workout scaler
    ↓
FTP/fitness personalizer
    ↓
Validator
    ↓
FastAPI + database
    ↓
React workout player
```

## Current System Components

### Extraction

- [main.py](./main.py)
- [src/cycling_workout_extractor/parser.py](./src/cycling_workout_extractor/parser.py)
- [src/cycling_workout_extractor/classifier.py](./src/cycling_workout_extractor/classifier.py)
- [src/cycling_workout_extractor/validator.py](./src/cycling_workout_extractor/validator.py)

The parser accepts timestamped description chapters or falls back to transcript text containing power, cadence, or phase keywords.

### Pattern Analysis

[src/generators/pattern_analyzer.py](./src/generators/pattern_analyzer.py) calculates median:

- Work duration
- Recovery duration
- Work interval count
- Main-set power
- Cadence
- Power by broad zone

### Generation

- [src/generators/scaler.py](./src/generators/scaler.py)
- [src/generators/personalizer.py](./src/generators/personalizer.py)
- [src/generators/workout_generator.py](./src/generators/workout_generator.py)

Generation is currently deterministic. It creates interval sequences from a template and reconciles the total duration after personalization.

### Backend and Frontend

- [backend/app/services/workout_service.py](./backend/app/services/workout_service.py)
- [frontend/src/lib/api.ts](./frontend/src/lib/api.ts)
- [frontend/src/App.tsx](./frontend/src/App.tsx)

The backend stores generated sessions and templates. The frontend maps user selections into the API request and drives the live workout display.

## Audit Findings

## Critical: Backend Failures Are Silently Replaced

The frontend catch path creates a synthetic workout whenever backend generation fails.

This fallback:

- Starts hard sessions around main-set intensity
- Caps easy sessions below a meaningful peak
- Uses repeated 30-second segments
- Derives RPM directly from zone
- Hides extraction, database, template, validation, or network failures

### Recommendation

Remove automatic synthetic generation from normal operation. Display a generation error and retry action. If fallback/demo mode remains, label it unmistakably.

## Critical: Easy/Medium/Hard Also Changes FTP

The frontend currently maps:

```text
easy   → beginner     → 180 W FTP
medium → intermediate → 240 W FTP
hard   → advanced     → 290 W FTP
```

This means difficulty changes both the workout and the rider's inferred ability.

### Recommendation

Store or request the user's FTP independently. Difficulty should change workout load, interval length, or recovery, but not the rider's physiology.

## Critical: Hard Difficulty Does Not Guarantee a Proper Warmup

The fallback starts hard at zone 6 or higher. The backend creates a five-minute warmup, but:

- It is a single flat segment.
- It is not guaranteed by the validator.
- It does not build progressively.
- Its duration is not adapted to workout type and difficulty.

### Recommendation

Require a progressive warmup for every generated session:

```text
Low aerobic
→ moderate aerobic
→ opener or primer
→ main set
```

Hard workouts should generally receive at least as much warmup preparation as medium workouts.

## Critical: Easy Workouts Have No Training Arc

Easy fallback sessions cycle between approximately zones 2–4, never reaching a modest relative peak. The backend also uses a simple 10% power reduction rather than a separate easy structure.

Easy should mean:

- Less total high-intensity work
- More recovery
- Lower peak
- Shorter hard efforts

It should not mean a completely flat session.

### Recommendation

Give easy workouts a reduced but recognizable arc:

```text
warmup → progression → controlled peak → recovery → cooldown
```

## High: Cadence Is Reduced to One Median

The analyzer calculates `default_cadence_rpm` across the complete template group. Every generated interval receives that one value.

This removes meaningful structure such as:

- Low-RPM strength work
- Normal-RPM endurance
- Fast-cadence drills
- High-RPM sprints
- Recovery at a relaxed cadence

### Recommendation

Model cadence per block, with:

- Minimum
- Target
- Maximum
- Source confidence
- Drill intent

Missing cadence must remain `null`, not `0`.

## High: Perceived Effort Is Treated as FTP Percentage

Source data commonly contains values such as `6/10` or `8/10`. These are perceived effort or instructor intensity, not reliable FTP fractions.

The current conversion is effectively:

```text
effort / 10 × FTP × fitness multiplier
```

### Recommendation

Separate these concepts:

- `rpe`: subjective effort
- `training_zone`: physiological category
- `target_ftp_percent`: intended power range
- `target_watts`: calculated range for a rider
- `power_source`: explicit or inferred

## High: Workout Types Do Not Have Distinct Generators

- Power delegates to Sweet Spot.
- Cadence delegates to Zone 2.
- Other types share generic work/recovery construction.

### Consequences

- Cadence sessions are not cadence drills.
- Power sessions may look like sustained Sweet Spot sessions.
- The workout type selected in the UI does not reliably predict structure.

### Recommendation

Create a policy or planner for every workout type.

| Type | Required Behavior |
|---|---|
| HIIT | Repeated high-intensity work and meaningful recovery |
| VO2max | Controlled high-aerobic efforts with sufficient recovery |
| Sweet Spot | Sustained sub-threshold work blocks |
| Zone 2 | Mostly stable aerobic effort with gentle transitions |
| Power | Short, force-oriented, often lower-cadence efforts |
| Cadence | Explicit low/high-cadence drills with stable RPM targets |

## High: Position-Based Medians Can Invent Unrealistic Profiles

Source workouts have:

- Different interval counts
- Different phase lengths
- Different set structures
- Missing cadence
- Different chapter conventions

A position-by-position median can produce a sequence that occurred in no source workout.

### Recommendation

Preserve repeated blocks and named phases. Select or cluster representative structures instead of averaging every interval position.

## High: Classification Is Too Eager

The classifier selects the first matched keyword according to priority. Generic language can override a more specific title.

The corpus includes workout titles classified as HIIT even where the title identifies Sweet Spot, VO2max, Cadence, or another more specific stimulus.

### Recommendation

Use weighted classification:

1. Exact title type
2. Repeated specific phrases
3. Description structure
4. Interval characteristics
5. Generic fallback
6. Unknown/review if confidence is insufficient

## High: Source Data Is Imbalanced

The 43 usable workout records are distributed approximately as:

| Type | Records |
|---|---:|
| HIIT | 31 |
| Power | 5 |
| VO2max | 2 |
| Zone 2 | 2 |
| Cadence | 2 |
| Sweet Spot | 1 |

### Recommendation

- Report confidence by type and duration.
- Do not claim equal statistical reliability for every category.
- Prefer reviewed canonical templates for sparse categories.
- Add enough examples per type before relying on purely aggregate templates.

## High: Extraction Yield Is Low

The source summary reports:

- 43 accepted workouts
- 101 videos missing intervals
- 5 skipped as non-workout

Only approximately 29% of the 149 candidates became usable.

### Recommendation

Improve the parser before adding more complex generation:

- Better timestamp chapter parsing
- Range support such as `30–60 seconds`
- Range cadence support such as `80–90 rpm`
- Common decimal and natural-language durations
- Transcript event merging
- Overlap and gap detection
- Explicit descriptions vs. commentary separation

## High: Zone Inference Is Ambiguous

The source corpus contains 895 intervals with an empty `zone`. Inference assumes:

- First low interval is warmup
- Last low interval is cooldown
- Low power after a hard effort is recovery
- High power is main set

These assumptions can misclassify primers, easy main work, or mixed sets.

### Recommendation

Keep zone fields separate:

```text
explicit source zone
inferred role
role confidence
```

Unknown should remain valid and reviewable.

## Medium: Current Templates Have Drifted

There are multiple template artifacts:

- `data/templates/workout_templates.json`
- `data/templates/workout_templates_v2.json`
- `backend/data/templates/workout_templates.json`
- Database rows
- Older generated workout files

The files contain different versions. Database seeding also stops completely if any templates already exist.

### Recommendation

Use one source of truth and version-aware migration:

```text
processed workouts
→ template compiler
→ versioned template artifact
→ idempotent database upsert
```

Do not allow the runtime to silently regenerate or use an older file.

## Medium: Public Durations Exceed Real Template Coverage

The public menu offers 20, 30, 40, and 60 minutes. The active v2 template artifact does not include comprehensive 40- or 60-minute coverage for every workout type.

### Recommendation

Advertise the actual supported matrix or explicitly label extrapolation. A 60-minute request should not quietly depend on a sparse 30-minute template unless that behavior is intentional and visible.

## Medium: Generated Results Expose Weak Invariants

Historical generated workouts contain:

- Zero-second recovery segments
- Many identical effort values
- One cadence across entire sessions
- Validation marked successful despite questionable structure

### Recommendation

Any segment with a non-positive duration must fail generation before reconciliation or persistence.

## Medium: Validation Measures Basic Technical Validity, Not Workout Quality

Current validation checks:

- Duration
- Extreme cadence bounds
- Extremely low power
- High recovery intensity
- Basic recovery ratio

It does not check:

- Warmup presence
- Progressive warmup
- Main-set peak
- Cooldown presence
- Easy/medium/hard separation
- Type-specific structure
- FTP target validity
- Cadence stability
- Estimated training load

### Recommendation

Create separate validators:

1. Schema validity
2. Safety constraints
3. Type/phase structure
4. Difficulty separation
5. Realism scoring

## Medium: Test Coverage Is Helper-Oriented

Existing tests are useful but mostly test individual rules. They do not establish whether the whole product produces a convincing workout.

### Recommendation

Add:

- End-to-end generation tests
- Golden fixtures
- Corpus parser tests
- Misclassification regressions
- User FTP stability tests
- Warmup and peak tests
- Cadence progression tests
- Template migration tests
- API error tests

## Target Workout Contract

A canonical generated segment should include:

```json
{
  "role": "main_set",
  "block_id": "hiit-1",
  "repetition": 3,
  "duration_seconds": 60,
  "rpe": 8,
  "training_zone": "VO2max",
  "target_ftp_percent_min": 105,
  "target_ftp_percent_max": 115,
  "target_watts_min": 252,
  "target_watts_max": 276,
  "cadence_rpm_min": 90,
  "cadence_rpm_max": 100,
  "recovery_after_seconds": 90,
  "source": {
    "template_id": 42,
    "template_version": 5,
    "inferred": false,
    "confidence": 0.94
  }
}
```

## Multi-Phase Implementation Plan

## Phase 0: Make Failures Visible

### Objective

Stop invalid or failed generation from looking successful.

### Work

1. Remove the automatic synthetic fallback.
2. Add explicit frontend generation errors and retry.
3. Label any demo-only workout clearly.
4. Add API error payloads with safe public messages.
5. Include generation and template versions in responses.
6. Reject zero- or negative-duration segments before persistence.
7. Add logging for rejected generation reasons.

### Acceptance Criteria

- A backend error never silently becomes a normal workout.
- Every generated response includes a traceable template version.
- Invalid segments cannot be persisted.
- The frontend has a test covering API failure behavior.

## Phase 1: Establish Regression Baselines

### Objective

Measure current behavior before changing generation logic.

### Work

1. Add real-workout fixtures.
2. Add one golden generated fixture per workout type.
3. Add easy/medium/hard fixtures for at least one type.
4. Record:
   - Total duration
   - Phase sequence
   - Peak effort
   - Average effort
   - Work/recovery ratio
   - Cadence transitions
   - Validation output
5. Add end-to-end API tests.
6. Add a supported type/duration matrix.
7. Add regression tests for the warmup and cadence symptoms.

### Acceptance Criteria

- A release cannot alter workout shape unintentionally.
- The same request produces the same result for the same version.
- Unsupported combinations fail explicitly or carry an explicit extrapolation label.

## Phase 2: Repair Extraction and Classification

### Objective

Increase the quality and coverage of source workouts.

### Work

1. Expand timestamp parsing.
2. Parse duration ranges and decimals.
3. Parse cadence ranges and approximate wording.
4. Preserve unknown values as `null`.
5. Deduplicate description/transcript events.
6. Detect overlaps and timeline gaps.
7. Use weighted classification instead of first match.
8. Add `classification_confidence`.
9. Add an `Unknown/Needs Review` category.
10. Preserve explicit text as provenance.
11. Save parser version with every record.

### Acceptance Criteria

- Specific workout titles are not overridden by generic interval keywords.
- Missing cadence is not represented as zero.
- Timeline coverage is measurable.
- Parser confidence is available for downstream filtering.

## Phase 3: Create a Canonical Block-Based Template Schema

### Objective

Stop flattening workout structure into medians.

### Work

1. Define named phases:
   - Warmup
   - Activation
   - Main set
   - Peak
   - Recovery
   - Cooldown
2. Represent repeated sets as blocks.
3. Add cadence range per block.
4. Add FTP target range per block.
5. Add RPE per block.
6. Store source workout IDs and confidence.
7. Record representative structure rather than arbitrary positional medians.
8. Preserve explicit vs. inferred values.
9. Version the schema.

### Acceptance Criteria

- Every supported template has a recognizable workout arc.
- Source provenance is retained.
- Cadence is modeled per block.
- Equivalent repeated sets are not flattened into unrelated individual segments.

## Phase 4: Consolidate Template Storage and Migration

### Objective

Create one authoritative template source.

### Work

1. Select one canonical generated template artifact.
2. Remove or archive stale template locations.
3. Make database seeding idempotent and version-aware.
4. Upsert templates by stable identifier and version.
5. Store template version in generated workouts.
6. Prevent runtime selection of stale versions.
7. Add a template coverage report.
8. Add a migration path for old database records.

### Acceptance Criteria

- A template has one build path and one runtime version.
- Rerunning seed/migration is safe.
- Generated workouts can be traced to their exact template.
- Missing type/duration combinations are explicit.

## Phase 5: Separate Rider Profile from Workout Difficulty

### Objective

Make difficulty independent of physiology.

### Work

1. Replace hardcoded FTP by difficulty.
2. Store or collect a stable user FTP.
3. Keep fitness profile separate from today's requested difficulty.
4. Introduce difficulty policies controlling:
   - Total work time
   - Recovery ratio
   - Peak intensity
   - Repeat count
   - Expected load
5. Calculate output load for each difficulty.

### Acceptance Criteria

- FTP remains constant when only difficulty changes.
- Easy, medium, and hard estimated load is monotonic.
- Difficulty changes workout demand without fabricating a new rider capability.

## Phase 6: Implement Macro-Arc Generation

### Objective

Guarantee a recognizable workout progression.

### Rules

Every standard workout should contain:

```text
warmup
→ optional activation
→ type-specific main set
→ meaningful peak
→ taper/recovery
→ cooldown
```

### Difficulty Policies

#### Easy

- More recovery
- Lower peak
- Shorter high-intensity work
- Modest progression

#### Medium

- Balanced work and recovery
- Clear main training objective
- Distinct peak

#### Hard

- Longer work or more repetitions
- Higher peak targets
- Shorter recovery within safe limits
- Full progressive warmup

### Acceptance Criteria

- Hard sessions never begin at main-set intensity.
- Easy sessions still have a relative peak.
- Workouts no longer look like random repeated intensity levels.
- Cooldown and recovery are required where appropriate.

## Phase 7: Build Type-Specific Planners

### Objective

Make workout type determine actual structure.

### Work

1. Implement dedicated planners for all six types.
2. Stop delegating Power to Sweet Spot.
3. Stop delegating Cadence to Zone 2.
4. Define type-specific:
   - Work duration ranges
   - Recovery ratio
   - FTP targets
   - Cadence targets
   - Repeat ranges
   - Peak behavior
5. Add trainer-reviewable policy configuration.

### Acceptance Criteria

- Power and Sweet Spot produce visibly different rides.
- Cadence and Zone 2 produce visibly different rides.
- The generated title/type predicts its internal structure.

## Phase 8: Implement a Power Model

### Objective

Translate subjective effort into explainable FTP target ranges.

### Work

1. Define mapping tables by workout type and training zone.
2. Prefer explicit FTP percentages when available.
3. Preserve RPE separately.
4. Use target ranges instead of a single percentage.
5. Calculate target watts for the user's FTP.
6. Add estimated normalized power and intensity factor.
7. Record whether values are source-derived or inferred.

### Acceptance Criteria

- `8/10` is not automatically treated as exactly 80% FTP.
- Power targets are explainable.
- UI terminology distinguishes RPE, FTP, watts, and display zone.

## Phase 9: Implement Cadence Policies

### Objective

Produce deliberate, stable RPM behavior.

### Work

1. Add cadence ranges by workout type and phase.
2. Keep cadence stable through repeated work blocks.
3. Limit adjacent cadence jumps unless a drill requires a jump.
4. Add low/high cadence drill patterns.
5. Permit `null` for unknown cadence.
6. Add cadence-aware validation.

### Acceptance Criteria

- RPM does not change randomly every interval.
- Cadence drills have purposeful transitions.
- A normal workout does not display one RPM for the entire session unless that is truly intended.

## Phase 10: Strengthen Validation

### Objective

Validate workout quality, not only data shape.

### Validation Layers

#### Schema

- Positive duration
- Supported role and type
- Valid target ranges
- Valid generation metadata

#### Safety

- Realistic FTP and watt ranges
- Realistic cadence
- Adequate recovery after high effort
- Cooldown duration
- Total high-intensity exposure

#### Structure

- Warmup before main set
- Main set before cooldown
- Type-specific block sequence
- Meaningful peak

#### Difficulty

- Monotonic estimated load
- Easy/medium/hard upper bounds
- Recovery differences

#### Provenance

- Template ID and version
- Data source IDs
- Parser version
- Inferred vs. explicit values

### Acceptance Criteria

- Zero-second blocks always fail.
- Hard workouts cannot omit warmup.
- Easy workouts cannot be entirely flat.
- Invalid cadence and power combinations fail.
- A failed result cannot be persisted.

## Phase 11: Improve API and Frontend Contracts

### Objective

Display and persist the concepts the generator actually uses.

### Work

1. Add a stable rider FTP field.
2. Display current target watts and cadence range.
3. Display named workout phase.
4. Add a pre-start workout overview.
5. Show source confidence or inferred targets.
6. Add clear network and generation errors.
7. Persist pause, skip, completion, and abandonment events.
8. Use environment variables for API configuration.
9. Remove success-shaped fallback output.

### Acceptance Criteria

- The UI does not invent physiology.
- Users can see the workout arc before starting.
- Failures are visible and actionable.
- Frontend and backend use the same segment schema.

## Phase 12: Calibration and Feedback

### Objective

Tune validated workouts using real user behavior.

### Feedback Inputs

- Post-workout difficulty
- Warmup adequacy
- Cadence realism
- Completion rate
- Segment skips
- Abandoned sessions
- Power and heart-rate streams, if later available

### Work

1. Collect structured post-session feedback.
2. Compare intended and perceived difficulty.
3. Identify overused or skipped blocks.
4. Review changes before publishing template updates.
5. Re-run full regression and safety tests.
6. Version template policy changes.

### Acceptance Criteria

- Template changes are evidence-based.
- User feedback cannot silently mutate production rules.
- Difficulty bands can be recalibrated.
- New versions are compared against prior quality metrics.

## Implementation Order

```text
1. Visible errors and no silent fallback
2. Golden and end-to-end tests
3. Better extraction and classification
4. Canonical block schema
5. Single versioned template source
6. FTP/profile/difficulty separation
7. Macro workout arcs
8. Type-specific planners
9. Power model
10. Cadence model
11. Strong validation
12. UI/API contract
13. User feedback and calibration
```

This sequence matters. Rewriting the scaler before fixing source meaning and template contracts would create a cleaner-looking implementation of the same underlying problems.

## Success Metrics

### Technical

- 100% positive segment durations
- Exact target workout duration within one second
- Warmup and cooldown present where required
- No stale-template generation
- Reproducible output for a generation version
- Full end-to-end type/duration coverage

### Workout Quality

- Hard sessions have lower starting intensity than main-set intensity.
- Easy sessions have a modest peak.
- Easy/medium/hard load is monotonically increasing.
- Cadence changes correspond to intentional blocks.
- Recovery is sufficient after high-intensity work.
- Type-specific structures are distinguishable.

### User Experience

- Fewer generation failures hidden from users
- Lower skip rate during main sets
- Better post-session difficulty ratings
- More users completing full workouts
- Reduced reports of unrealistic RPM or flat workouts

## Immediate First Changes

If only one implementation iteration is available, complete the following:

1. Remove silent frontend fallback.
2. Keep FTP fixed across difficulty.
3. Require a progressive warmup.
4. Require a relative peak for easy workouts.
5. Reject zero-duration intervals.
6. Preserve block-level cadence instead of a template-wide median.
7. Add regression tests for easy, medium, and hard HIIT.

These changes directly address the most visible user symptoms while establishing the foundations for the larger redesign.
