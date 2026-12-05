# Cyc.ly Workout Generation Interview Guide

## Project Summary

Cyc.ly turns instructor-led cycling videos into personalized interval workouts. It extracts workout instructions from YouTube descriptions or transcripts, summarizes usable records into workout templates, scales a template to a requested duration, and personalizes target power using a rider's FTP. A FastAPI backend persists and serves workouts, while a React frontend guides the rider through each timed segment.

The current generator is deterministic and rule-based. It is not currently an AI or machine-learning system.

## Version 2 Improvements (Implemented)

The original sections below describe the baseline system and the problems found during the first audit. Version 2 addresses the highest-impact findings with an implemented end-to-end redesign.

### V2 Architecture

```text
YouTube metadata + description + transcript
    ↓
Versioned parser
    ├─ duration, RPE, cadence, and power ranges
    ├─ event merging and deduplication
    └─ timeline gaps and overlaps
    ↓
Weighted classification with confidence
    ↓
Reviewed workout records
    ↓
Canonical v5 block templates
    ↓
Type-specific deterministic planners
    ↓
Stable-FTP power personalization
    ↓
Schema, safety, and workout-structure validation
    ↓
Versioned persistence + visible API errors
    ↓
React workout preview and player
    ↓
Pause, skip, completion, abandonment, and feedback events
```

Generation remains deterministic and explainable. AI or machine learning is still not required to produce a workout.

### 1. Failures Are No Longer Hidden

The React application no longer creates a normal-looking synthetic workout when backend generation fails.

V2 now:

- Displays actionable network and generation errors.
- Provides retry actions.
- Rejects malformed or non-positive segments instead of inventing duration, cadence, or target values.
- Uses `VITE_API_BASE_URL` for API configuration.
- Returns structured API error details for template, validation, and generation failures.

This makes template, validation, database, and connectivity failures visible during normal use.

### 2. FTP Is Stable Across Difficulty

The rider's FTP is now collected and persisted independently of today's difficulty choice.

```text
easy / medium / hard
    change work duration, repetition count, recovery, peak target, and estimated load

rider FTP
    remains constant for all three difficulty levels
```

The frontend defaults FTP from local storage and allows the user to edit it. Generation validates that FTP is within the supported 50–500 W range. Easy, medium, and hard plans now produce monotonically increasing estimated training load without fabricating a different rider physiology.

### 3. Generation Uses Named Blocks and Macro Arcs

Every generated standard workout now follows a recognizable arc:

```text
progressive warmup
→ activation
→ type-specific main set
→ relative peak
→ recovery or taper
→ cooldown
```

Segments contain explicit fields such as:

- `role`
- `block_id`
- `repetition`
- `duration_seconds`
- `rpe`
- `training_zone`
- FTP percentage range
- Rider-specific watt range
- Cadence range
- `recovery_after_seconds`
- Source and generation provenance

The planner replaces arbitrary position-by-position interval generation with repeatable, policy-driven blocks. A 20-, 30-, or 40-minute result must reconcile to the exact requested duration without creating zero-second segments.

### 4. All Six Workout Types Have Distinct Policies

Power and Cadence no longer delegate to unrelated generators.

| Workout type | V2 behavior |
|---|---|
| HIIT | Repeated high-intensity work with meaningful recovery and a final peak |
| VO2max | Longer high-aerobic work with substantial recovery |
| Sweet Spot | Sustained sub-threshold work blocks |
| Zone 2 | Stable aerobic work with a modest peak and intentional transitions |
| Power | Short, higher-force, lower-cadence efforts |
| Cadence | Explicit alternating low/high-RPM drill blocks with stable targets |

Difficulty changes the policy parameters, not the workout's identity.

### 5. RPE, FTP, and Watts Are Separate

V2 no longer treats every `/10` source value as a direct FTP percentage.

The generated contract separately records:

```text
rpe
training_zone
target_ftp_percent_min / max
target_watts_min / max
power_source
```

RPE remains a perceived-effort value. Training zone is a physiological category. FTP percentage and watts are explicit target ranges calculated for the user's stable FTP. The planner also estimates normalized training load for comparing easy, medium, and hard versions.

### 6. Cadence Is Block-Aware

Templates can preserve cadence ranges by phase instead of one median for the entire session. V2 output allows:

- Stable RPM within repeated work blocks
- Lower cadence for power work
- Alternating low/high cadence drills
- Relaxed recovery cadence
- `null` cadence when the source does not provide enough evidence

Validation rejects reversed, implausibly low, or implausibly high cadence ranges.

### 7. Extraction and Classification Preserve Meaning

The v2 parser adds:

- `MM:SS`, `H:MM:SS`, timestamp ranges, decimals, and natural-language durations
- Duration ranges such as 30–60 seconds
- Cadence ranges and approximate wording
- Nullable unknown cadence and RPE values
- Description/transcript event merging and deduplication
- Timeline gap, overlap, and coverage metadata
- Source text and parser version provenance

Classification now scores title evidence before generic description evidence. It records confidence and can return `Unknown/Needs Review` instead of forcing a weak category.

### 8. Templates Have One Authoritative Build Path

`data/templates/workout_templates.json` is now the only canonical runtime artifact.

The v5 template build:

1. Mirrors reviewed workout records into processed data.
2. Compiles workload, block, cadence, source, and confidence metadata.
3. Writes one versioned schema-v5 artifact.
4. Upserts templates by workout type and duration.
5. Removes database rows not represented by the artifact.
6. Rejects stale versions at runtime.

Database seeding is idempotent. Generated workouts retain the exact template, schema, parser, and generation versions used to create them. Unsupported type/duration combinations fail explicitly rather than silently using a nearest template.

The rebuild commands are:

```bash
python backend/scripts/rebuild_templates_v2.py
cd backend
python -m app.scripts.seed_templates
```

### 9. Validation Checks Workout Quality, Not Only Shape

The v2 validator layers include:

1. Schema validity
   - Positive duration
   - Valid power and cadence ranges
   - Required generation metadata
2. Safety
   - Recovery intensity
   - Cadence realism
   - Sufficient high-intensity recovery
3. Structure
   - Progressive warmup before work
   - Main set before cooldown
   - Meaningful peak
   - Required type-specific roles
4. Difficulty and realism
   - Stable FTP
   - Exact duration
   - Monotonic estimated load
5. Provenance
   - Template version
   - Generation version
   - Source IDs and confidence
   - Inferred versus explicit data

Invalid results are rejected before database persistence.

### 10. Frontend and Feedback Are Contract-Aware

The frontend now shows the generated workout before the rider starts it. The preview and live player expose:

- Named phase
- Repetition
- Total segment time
- Target watts
- FTP percentage range
- Cadence range
- RPE and training zone
- Inferred status and source confidence
- Template provenance and source confidence

The player persists:

- Pause and resume
- Segment skip
- Completion
- Abandonment
- Post-workout difficulty feedback

These events provide future calibration evidence without silently mutating production workout policies.

### 11. V2 Regression Coverage

The new tests protect:

- All six type-specific workout shapes
- Exact target duration and positive segment duration
- Progressive warmup and cooldown placement
- Easy/medium/hard load ordering
- Stable FTP across difficulty
- Power versus Sweet Spot structure
- Cadence drill progression
- Parser ranges, unknown values, merging, and timeline metadata
- Weighted title-first classification
- Golden workout fixtures
- Legacy persisted workout compatibility
- Stale-template rejection and idempotent seeding
- Persistence prevention for invalid generation

Current verification is:

```text
Python: 36 tests passing
Frontend: production TypeScript/Vite build passing
Template seeding: repeatable and version checked
```

### V2 Interview Summary

> Version 2 changes Cyc.ly from a flattened median generator into a constraint-based workout planner. Source records are classified with confidence and preserved with provenance; approved type-specific blocks create a real warmup, main set, peak, recovery, and cooldown; and rider FTP stays stable while requested difficulty changes workout demand. The output is versioned, strictly validated, and surfaced in the UI without success-shaped fallback behavior.

> The sections below are retained as the original pre-V2 baseline and interview notes. Statements under "current" behavior in those sections describe the system before the V2 implementation.

## System Architecture

```text
YouTube playlists
    ↓
Metadata and transcript extraction
    ↓
Workout classification and interval parsing
    ↓
JSON workout records
    ↓
Pattern analysis
    ↓
Workout templates
    ↓
Type-specific scaling
    ↓
FTP/difficulty personalization
    ↓
Validation and persistence
    ↓
React workout player
```

### Data Collection

The root [main.py](./main.py) workflow:

1. Reads playlist configuration from [config.yaml](./config.yaml).
2. Uses the YouTube Data API to collect video metadata.
3. Filters likely non-workout content.
4. Parses timestamped description chapters.
5. Falls back to transcript extraction when chapters are unavailable.
6. Classifies each video by workout type.
7. Writes accepted workouts to JSON.

The extraction package lives in [src/cycling_workout_extractor/](./src/cycling_workout_extractor/).

### Pattern Analysis

[src/generators/pattern_analyzer.py](./src/generators/pattern_analyzer.py) groups records by workout type and duration. It calculates:

- Median work duration
- Median recovery duration
- Median interval count
- Main-set power
- Power by broad phase
- A position-based power profile
- One median cadence for the workout

The result is a template consumed by the generator.

### Workout Generation

[src/generators/scaler.py](./src/generators/scaler.py) creates the interval structure:

- HIIT: repeated work and recovery
- VO2max: repeated high-intensity work and recovery
- Sweet Spot: sustained work and recovery
- Zone 2: continuous aerobic main set
- Power: currently reuses Sweet Spot behavior
- Cadence: currently reuses Zone 2 behavior

[src/generators/personalizer.py](./src/generators/personalizer.py) then applies fitness-level adjustments and converts the template's `/10` intensity value into watts using FTP.

### Validation

[src/generators/validator.py](./src/generators/validator.py) checks:

- Total duration
- Broad cadence bounds
- Unrealistically low work power
- Recovery intensity
- Recovery/work ratio
- Large intensity jumps

The current validator does not comprehensively verify warmup structure, peak intensity, training type, cadence continuity, or positive duration for every segment.

### Backend

The FastAPI service in [backend/](./backend/) provides:

- Workout generation
- Template listing
- Available workout types and durations
- Generated workout retrieval
- Template quality reporting

SQLAlchemy stores workout templates and generated workouts. SQLite is used for local development, with PostgreSQL represented as the production option.

### Frontend

The React application in [frontend/](./frontend/) lets the user choose:

- Workout type
- Duration
- Easy, medium, or hard difficulty

The player displays:

- Current zone
- Next zone
- Segment and workout time
- Cadence
- Pause and skip controls

## Why a Rule-Based System Was Chosen

A deterministic generator is appropriate for the current data because:

- Output is reproducible.
- Every interval can be explained.
- Safety and duration constraints can be tested.
- A small dataset is not sufficient for unconstrained machine learning.
- The product needs credible workout structure more than novelty.

The current source data is limited, noisy, subjective, and imbalanced toward HIIT. A machine-learning model could produce realistic-looking but unsafe or incoherent interval structures. A constraint-based system can enforce physiologically sensible boundaries.

A future model could rank validated templates, estimate difficulty, or predict user suitability rather than generating unconstrained workouts.

## Current Data Findings

The usable source corpus currently contains 43 workout files:

- 31 HIIT
- 5 Power
- 2 VO2max
- 2 Zone 2
- 2 Cadence
- 1 Sweet Spot

This imbalance means HIIT templates have substantially more evidence than the other types.

The extraction log records 149 candidate videos:

- 43 accepted
- 101 missing intervals
- 5 skipped as non-workout

The extraction yield is approximately 29%. Better parsing and classification are therefore major parts of improving generation.

All 43 accepted source workouts contain intervals whose `zone` is initially empty. Zone values must later be inferred from intensity and position. The analyzer currently generates 521 review records for unresolved or ambiguous interval labeling.

## Main Problems Identified

### 1. Difficulty Changes the Rider's Assumed Physiology

The frontend currently maps:

```text
easy   → beginner     → FTP 180
medium → intermediate → FTP 240
hard   → advanced     → FTP 290
```

FTP is a rider capability and should remain stable when only workout difficulty changes. Difficulty should change training load, not silently replace the rider profile.

### 2. Hard Workouts Can Lack a Proper Warmup

The fallback UI path begins hard workouts near their main-set intensity. The backend usually includes a five-minute warmup, but it is flat, fixed, and not strongly validated.

Warmups should progressively increase intensity and may need to become longer or more gradual for harder sessions.

### 3. Easy Workouts Can Lack a Peak

An easy workout should reduce total load, not remove all progression. The frontend fallback caps easy sessions at low intensity, so the session never has a meaningful relative climax.

An easy workout can still progress through a modest peak and then taper into cooldown.

### 4. Cadence Is Averaged Away

Pattern analysis calculates one median RPM and applies it to every generated interval. This removes distinctions between:

- Strength blocks
- Endurance blocks
- Sprints
- High-cadence drills
- Recovery riding

Cadence should be modeled per training block, not per template.

### 5. Perceived Effort Is Treated as FTP Percentage

A value such as `8/10` is generally a subjective or instructor-defined effort. The current generator treats it as 80% FTP. That conversion is not physiologically reliable across workout types.

The system needs separate fields for:

- Perceived effort
- Training zone
- FTP target percentage
- Target watts
- Source confidence

### 6. Multiple Workout Types Reuse the Wrong Structure

Power currently delegates to Sweet Spot scaling, while Cadence delegates to Zone 2 scaling. This causes different workout goals to share effectively identical structures.

### 7. Aggregation Destroys the Workout Arc

Position-based medians combine workouts with different:

- Interval counts
- Warmup lengths
- Recovery patterns
- Main-set designs
- Cadence blocks

The resulting profile can be an interval sequence that did not occur in any source workout.

### 8. Some Videos Are Misclassified

Classification uses the first matching keyword according to a fixed priority list. A generic word such as "intervals" can override a more specific title such as "Sweet Spot Endurance."

Classification should use weighted evidence, title specificity, and an explicit unknown state.

### 9. Missing Data Is Represented as Zero

Missing cadence can become `0`, and the later template process substitutes a template-wide cadence. `0` should mean invalid cadence, while `null` should mean the source did not provide cadence.

### 10. Template Versions Have Drifted

The repository contains:

- Multiple JSON template files
- Database templates
- Seed scripts with skip-on-existing behavior
- Generated artifacts from older logic

The runtime can therefore use data that differs from the latest analyzer output.

### 11. Failures Can Look Like Success

When backend generation fails, the frontend creates a synthetic workout. This is visually indistinguishable from a real generated workout and makes backend problems difficult to diagnose.

Backend failures should be displayed or explicitly labeled as demo mode.

### 12. Current Tests Do Not Protect the Full User Experience

Existing tests primarily cover:

- Interval counts
- Duration reconciliation
- Recovery clamping
- Fitness multipliers
- Warmup limits

They do not fully cover:

- Extraction
- Classification
- End-to-end API behavior
- Real template fixtures
- Easy/hard progression
- Cadence behavior
- FTP consistency
- Database template versions
- Frontend fallback behavior

## The Recommended Target System

The best next architecture is:

> A data-informed, constraint-based workout generator with canonical block templates, explicit training phases, deterministic safety rules, and versioned source provenance.

A future template could be represented as:

```yaml
workout_type: HIIT
duration_seconds: 1800
difficulty: hard
blocks:
  - role: warmup
    duration_seconds: 300
    target_ftp_percent: [50, 65]
    cadence_rpm: [80, 90]
    progression: ascending
  - role: primer
    repeat: 2
    work_seconds: 30
    recovery_seconds: 60
    target_ftp_percent: [85, 100]
  - role: main_set
    repeat: 6
    work_seconds: 60
    recovery_seconds: 90
    target_ftp_percent: [105, 115]
    cadence_rpm: [90, 100]
  - role: peak
    duration_seconds: 30
    target_ftp_percent: [115, 130]
  - role: cooldown
    duration_seconds: 300
    target_ftp_percent: [40, 60]
    cadence_rpm: [70, 85]
```

## Important Interview Questions and Answers

### What is Cyc.ly?

Cyc.ly converts cycling-video workout patterns into personalized interval sessions. Users choose a type, duration, and difficulty, and the system generates a timed ride with target intensity and cadence.

### Is the project using AI?

Not currently. It is a deterministic, template-driven system. Pattern extraction is automated, but generation uses rules and statistics rather than an LLM or neural model.

### Why use extracted workout data?

The data is intended to preserve realistic instructor behavior instead of inventing arbitrary interval combinations. It provides work/rest examples, intensity progression, cadence targets, and broad workout structures.

### What was the hardest technical problem?

Normalizing inconsistent human workout descriptions into a dependable schema. Source videos use different labels, chapter formats, cadence descriptions, missing values, and subjective intensity.

### How does generation work today?

The system:

1. Selects a template.
2. Scales duration and repetition count.
3. Creates work and recovery intervals.
4. Applies fitness-level adjustments.
5. Converts intensity to watts from FTP.
6. Validates the result.
7. Persists the generated session.

### Why is cadence currently inconsistent?

Cadence is not yet represented as a block-level feature. The system reduces source cadence to one median and then applies it throughout the generated workout. The frontend fallback also derives RPM from rapidly changing zones.

### Why is a warmup missing for hard workouts?

The backend intends to add a warmup, but its structure is not progressive or sufficiently validated. In the fallback UI, hard sessions begin at main-set intensity because the simple fallback contains no warmup phase.

### Why can easy workouts feel too easy?

Easy is currently implemented as a flat multiplier reduction. It reduces all power but does not preserve a workout arc. Easy sessions need lower total load while still including a modest progression and peak.

### What should difficulty control?

Difficulty should control:

- Number or duration of work intervals
- Recovery/work ratio
- Peak target
- Total time at higher intensity
- Estimated training load

It should not change the rider's FTP.

### Why not use an LLM for generation?

Generation needs stable safety boundaries and reproducible output. The corpus is also too small and unbalanced for reliable open-ended generation. A constraint-based model is easier to test, explain, and validate.

### How would machine learning fit later?

It could be used to:

- Rank templates for a user
- Classify workout type
- Estimate extraction confidence
- Match user feedback to generated patterns
- Recommend suitable difficulty

It should initially work inside validated templates rather than invent raw interval sequences.

### How do you measure quality?

Potential measures include:

- Correct warmup and cooldown presence
- Proper type-specific structure
- Monotonic estimated load across difficulty
- Cadence plausibility and stability
- Recovery sufficiency
- FTP target consistency
- User completion and skip rate
- Post-workout perceived-difficulty feedback
- Trainer-reviewed quality scores

### What did this project teach you?

The biggest lesson is that a good generator depends on reliable data contracts and explicit invariants. Averaging raw data can erase the structure users care about. Domain concepts also need to remain separate: perceived effort, FTP, training zone, cadence, fitness, and requested difficulty are related, but they are not interchangeable.

### What is the next major technical milestone?

Replace flattened median templates with versioned, block-based templates and implement type-specific workout arcs. Before that, the system needs strong end-to-end tests and visible error handling.

## Technical Tradeoffs

### Deterministic Generation vs. AI Generation

Deterministic generation:

- Is reproducible
- Is easy to test
- Has explainable output
- Can enforce hard safety boundaries

AI generation:

- Can produce more variation
- Requires a larger and cleaner dataset
- Is harder to validate
- Is less predictable

### Generic Templates vs. Curated Structures

Generic templates scale automatically but can lose source accuracy. Curated representative structures are more realistic but require review and maintenance.

The recommended approach is a hybrid:

- Extract candidates automatically.
- Cluster similar structures.
- Review representative templates.
- Use deterministic rules to adapt approved templates.

### More Personalization vs. Simpler Inputs

Detailed personalization requires:

- Stable FTP
- Training goals
- Available days
- Health constraints
- Preferred cadence
- Recent fatigue or training load

The current interface only supplies basic selections, so the system should not imply precision it does not have.

## Scalability Considerations

Future improvements can include:

- Background source ingestion
- Versioned template compilation
- Database migrations for schema changes
- Cached template discovery
- Structured observability
- User feedback events
- Batch quality reporting
- Queue-based reprocessing after parser upgrades

Redis is listed as optional infrastructure but is not currently essential to the generation path. SQLite is suitable for local development, while PostgreSQL is the more appropriate shared production store.

## Safety Considerations

Cyc.ly should not present generated sessions as medical advice. Useful boundaries include:

- Rejecting malformed data
- Capping unrealistic power and cadence
- Preserving warmup and cooldown
- Avoiding excessive high-intensity exposure
- Encouraging users to stop if they experience pain or dizziness
- Making estimated power and cadence clearly visible
- Avoiding unsupported personalization claims

## Suggested Interview Closing

> Cyc.ly is currently a deterministic workout compiler: source videos provide examples, pattern analysis creates reusable templates, and a rule-based generator personalizes those templates for the rider. The main lesson has been that realistic generation depends on preserving workout structure and data meaning rather than only matching duration. My next step is a block-based, versioned template system that separates FTP, fitness, and difficulty while enforcing intentional warmups, peaks, recovery, and cadence behavior.
