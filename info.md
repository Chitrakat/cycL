# Cyc.ly Product and Commercialization Brief

## Purpose of this document

Use this document to understand the Cyc.ly product, explain it to technical and nontechnical audiences, evaluate commercialization strategies, and prepare for a possible acquisition or sale.

This is a product brief, not a valuation or legal opinion.

## Product overview

Cyc.ly is a cycling workout application that turns instructor-led YouTube cycling workouts into structured, customizable interval sessions.

The product combines:

- YouTube workout metadata
- Video descriptions
- Video transcripts
- Deterministic workout parsing
- Workout classification
- Workout templates
- Type-specific workout planners
- Relative intensity and cadence targets
- A React workout preview
- A live workout player
- Session event tracking

The current system is deterministic and explainable. It does not use machine learning or an LLM to generate a workout.

## Core problem

Cycling instructors publish thousands of useful workouts on YouTube, but riders usually need to manually follow timestamps, switch effort levels, remember cadence targets, and calculate recovery. General fitness apps may provide training plans, but they do not automatically transform instructor-led YouTube rides into a structured workout experience.

Cyc.ly solves this by extracting structured instructions from a video and presenting them as timed cycling intervals.

## Target users

### Primary users

- Indoor cycling riders
- Fitness cyclists
- Peloton-style or instructor-video users
- Riders who follow YouTube cycling classes
- People who want guided indoor cycling without entering a workout entirely by hand

### Secondary users

- Cycling coaches
- Fitness studios
- YouTube cycling instructors
- Content creators who want to turn their videos into interactive workouts
- Fitness-platform companies seeking workout-content transformation technology

## User journey

1. The user opens Cyc.ly.
2. The user selects a workout type.
3. The user selects a duration.
4. The user selects a rider level.
5. The user selects an easy, medium, or hard intensity.
6. The system finds an exact workout template.
7. The backend validates and generates the workout.
8. The user previews the workout profile.
9. The user starts the workout.
10. The live player displays the current phase, cadence, relative intensity, RPE, remaining phase time, and total remaining time.
11. The user can pause, resume, skip, stop, or abandon the workout.
12. At completion, the user reports whether the difficulty felt too easy, just right, or too hard.

## Current features

### YouTube workout extraction

- Reads video metadata and descriptions
- Falls back to transcript data
- Parses timestamp ranges
- Recognizes natural-language durations
- Extracts work and recovery duration ranges
- Extracts RPE when available
- Extracts cadence ranges
- Preserves source text and parser provenance
- Merges duplicate description and transcript events
- Identifies timeline gaps and overlaps
- Records extraction coverage and confidence
- Except this is how we made the data, this is not a feature. 

### Workout classification

- Classifies workouts as HIIT, VO2max, Sweet Spot, Zone 2, Power, or Cadence
- Uses title evidence before generic description evidence
- Records confidence
- Returns an unknown/needs-review state instead of making weak guesses

### Workout generation

- Uses named workout blocks
- Uses progressive warmups
- Uses activation, main-set, peak, recovery, taper, and cooldown roles
- Generates easy, medium, and hard workout policies
- Uses relative intensity instead of rider-specific FTP/watts
- Separates RPE, training zone, and relative intensity
- Uses block-aware cadence ranges
- Reconciles generated segments to exact requested durations
- Rejects unsupported workout type/duration combinations

### Backend

- FastAPI REST API
- SQLAlchemy database integration
- PostgreSQL-ready production configuration
- SQLite support for local development
- Versioned workout templates
- Generated workout persistence
- Structured API error responses
- Workout lifecycle event persistence
- Template quality reporting

### Frontend

- React and TypeScript interface
- Responsive desktop and mobile layouts
- Workout generation modal
- Interactive workout profile preview
- Animated live workout visualization
- Multiple circle display styles
- Live settings panel
- Pause, resume, skip, stop, and feedback controls
- Safe-area support for mobile devices
- Reduced-motion support

## Supported workout types

| Workout type | Product behavior |
|---|---|
| HIIT | Repeated high-intensity intervals with meaningful recovery and a final peak |
| VO2max | Longer controlled high-aerobic efforts with substantial recovery |
| Sweet Spot | Sustained sub-threshold work blocks |
| Zone 2 | Stable aerobic work with a modest peak |
| Power | Short higher-force efforts with lower-cadence targets |
| Cadence | Alternating low-RPM and high-RPM drill blocks |

## Supported durations

The standardized durations are 20, 30, 40, and 60 minutes.

The system rejects a requested workout when it does not have an exact compatible template. It does not silently substitute a nearby workout duration or template.

## Product differentiation

Cyc.ly is differentiated by the combination of:

- YouTube workout import
- Instructor-led content transformation
- Structured interval extraction
- Workout-template persistence
- Workout preview before the session
- Type-specific workout planning
- No rider FTP requirement
- Relative-intensity output
- Block-aware cadence
- Source and generation provenance
- Deterministic, explainable generation
- Post-workout difficulty feedback
- Responsive live-player experience

The main defensible asset should be treated as a working system with data pipelines and quality rules, not as a single visual application or a claimed AI system.

## Current technology stack

### Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy
- SQLite for local development
- PostgreSQL-ready database configuration

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS
- p5.js for animated visuals

### Data and generation

- YouTube metadata and transcript workflows
- JSON processed workout records
- Rule-based parser and classifier
- Versioned canonical workout templates
- Deterministic type-specific generation
- Schema, safety, structure, realism, and provenance validation

### Testing

- Python pytest
- Unit and integration tests
- In-memory SQLite tests
- Golden workout fixtures
- Frontend TypeScript and Vite production build

## Current QA and product maturity

The repository has strong automated coverage for:

- YouTube extraction formats
- Range parsing
- Event merging
- Timeline gaps and overlaps
- Classification
- Exact workout durations
- Positive segment durations
- Workout macro-arcs
- Difficulty progression
- Cadence and intensity ranges
- Workout type differences
- Template versions
- Stale-template rejection
- Invalid result rejection
- Database persistence
- Legacy workout compatibility

Current verification includes 36 passing Python tests and a successful frontend production build.

Not yet present:

- Production authentication
- Production payments or billing
- A dedicated React/browser test suite
- Public app deployment documented in the repository
- Mobile native applications
- Wearable or smart-bike integrations
- Real-time cadence, power, and heart-rate device data
- Large-scale telemetry or analytics
- Formal customer support operations

## Commercialization options

Cyc.ly could be monetized in several ways. The best model depends on whether the product is sold to consumers, studios, instructors, or platform companies.

### 1. Direct-to-consumer subscription

Offer monthly or annual subscriptions for:

- Unlimited workout generation
- Workout preview and live player
- Saved workout history
- More workout types and durations
- Difficulty and rider-level personalization
- Workout feedback and progress tracking

Suggested free-versus-paid split:

- Free: a limited number of workouts per month
- Free: standard workout preview
- Paid: unlimited generation
- Paid: saved workout history
- Paid: advanced workout structure and progression
- Paid: planned training weeks
- Paid: integrations and performance tracking

This model is suitable for a consumer fitness app, but it requires:

- Stable hosting
- User accounts
- Payments
- Cancellations and refunds
- Customer support
- Privacy controls
- A repeatable customer acquisition strategy

### 2. One-time premium app or workout pack

Sell:

- A standalone app license
- A premium desktop or mobile package
- Curated workout packs
- Instructor-branded workout collections

One-time purchases are easier to communicate, but the product can lose recurring revenue. A recurring model is usually stronger for ongoing workout generation and improvements.

### 3. Instructor or studio SaaS

License the transformation system to:

- Cycling instructors
- Independent coaches
- Fitness studios
- Online cycling programs

Instructors could:

- Upload or link their own videos
- Review extracted intervals
- Publish branded workouts
- Offer scheduled training plans
- Track participant completion

This model may have higher value than a consumer app because instructors and studios already have a content and distribution advantage.

Revenue examples:

- Monthly subscription by instructor
- Studio seat licenses
- Per-published-workout pricing
- Enterprise annual contract
- Revenue sharing on participant subscriptions

### 4. API or embedded technology

Sell access to the extraction and workout-generation system as an API for fitness platforms.

Possible buyers include:

- Cycling apps
- Fitness platforms
- Indoor bike software
- Gym software providers
- Wellness applications
- Content-management platforms

Pricing could be based on:

- Monthly API usage
- Processed videos
- Generated workouts
- Premium support
- Custom workout types
- Self-hosted deployment
- Training and integration services

This option depends on improved extraction accuracy, service reliability, API documentation, and intellectual-property rights.

### 5. YouTube/video-to-workout conversion tool

Position Cyc.ly as a workflow tool rather than only a consumer cycling app:

- Turn a YouTube workout into a timed ride
- Turn a workout description into an interval table
- Review and correct extracted values
- Export a workout to another format
- Publish or share a workout

Potential users include:

- Coaches
- Group fitness instructors
- Triathlon coaches
- Fitness editors
- Video-production teams

A focused B2B conversion tool may be easier to sell than a generic consumer fitness app.

### 6. White-label or enterprise license

License the React player, backend, templates, or extraction pipeline to an organization that wants to operate Cyc.ly under its own brand.

Licensing could include:

- Source code
- Brand customization
- Private template libraries
- Custom workout types
- Hosted deployment
- Professional integration
- Maintenance and support

This model can create large contracts but requires the product to be well documented and reliably deployable.

### 7. Acquisition or asset sale

A buyer could acquire the project for its:

- Working React and FastAPI application
- Workout extraction pipeline
- Workout templates
- Provenance and validation system
- YouTube workout dataset
- Generated event feedback
- Source code
- Brand and domain
- Roadmap and technical implementation

The most likely acquirers would be:

- Cycling training platforms
- Indoor fitness companies
- Content and creator-platform companies
- Gym and studio software providers
- Fitness device companies
- Health and wellness platforms

A buyer would typically assess whether the code, data, brand, and third-party integrations can be legally and operationally transferred.

## Recommended initial commercialization strategy

The most practical first strategy is a **B2C subscription with a B2B upsell**.

### Phase 1: Consumer pilot

- Deploy a stable hosted MVP
- Add account creation
- Add Stripe billing
- Limit free use
- Add paid premium access
- Add saved workouts
- Collect workout completion and difficulty feedback
- Run a small paid-user pilot
- Measure retention and willingness to pay

### Phase 2: Instructor beta

- Add source-video review and correction
- Let instructors publish their own workouts
- Add branded workout pages
- Offer studio or coach subscriptions
- Measure whether instructors generate and distribute enough workouts to justify a B2B product

### Phase 3: Integration or licensing

- Package the extraction API
- Provide documentation
- Offer enterprise pilots
- License a hosted or self-hosted deployment
- Pursue cycling platforms and studios

## Revenue assumptions to validate

Before choosing a price, test:

- How many users complete workouts
- How many users generate a second workout
- Which workout types are most popular
- Whether users prefer 20, 30, 40, or 60 minutes
- Whether users return weekly
- Whether instructor-branded content improves conversion
- Whether users expect YouTube connection, video playback, or only interval guidance
- Whether users are willing to pay for saved history and planned workouts
- Whether studios will pay more for branded or private content

## Pricing experiments

### Consumer

- Free: 3 workouts per month
- Monthly: approximately $7–15
- Annual: approximately $60–120
- Premium: planned training schedules and integrations

Do not use a final price until validated with real customers.

### Coach or instructor

- Starter: approximately $20–50 per month
- Studio: approximately $100–300 per month
- Enterprise: custom annual agreement

### API or embedded

- Usage tier based on processed videos or generated workouts
- Enterprise support and custom integration separately

## Key business and legal risks

### YouTube terms and content rights

The product may need to comply with YouTube platform terms and API policies.

The repository may extract information from YouTube, but that does not itself grant a right to:

- Repackage an instructor's copyrighted video
- Rebrand the instructor's content
- Redistribute the workout commercially
- Claim source workout ownership
- Make the full experience depend on unauthorized downloading or redistribution

The product should obtain rights or permissions before commercializing instructor-owned content.

### Music and video rights

The live player may direct a rider to follow a workout, but the source video could contain licensed music or paid instructor content.

A sale or commercialization plan should identify what the product stores, streams, embeds, links to, or republishes.

### Trademark and brand

Confirm that Cyc.ly or a similar name does not conflict with an existing trademark before building a brand, domain, app store page, or acquisition deck.

### Safety and fitness liability

Workout apps should include:

- Medical and fitness disclaimers
- Rider responsibility warnings
- Stop-on-pain or stop-on-dizziness guidance
- Clear difficultly and intensity labels
- No guarantee of health outcomes
- Optional physician-consultation guidance

The system should not claim to diagnose or treat health conditions.

### Data and privacy

The product may collect:

- User identity
- Workout preferences
- Generated workouts
- Workout event history
- Difficulty feedback
- Device data if integrations are added later

Production plans require:

- A privacy policy
- Consent language
- Data retention rules
- Account deletion
- Data export
- Security controls
- Appropriate database and API protection

## Technical work required before sale or investment

The following work would reduce buyer or investor risk:

1. Add authentication and account management.
2. Add billing, cancellation, refunds, and invoices.
3. Add hosted database migrations and deployment documentation.
4. Add CI for tests and builds.
5. Add API integration tests.
6. Add frontend component and browser tests.
7. Add production logging and monitoring.
8. Add rate limiting and abuse protection.
9. Add error tracking and API metrics.
10. Add privacy and account deletion workflows.
11. Add backup and disaster recovery procedures.
12. Add an extraction quality dashboard.
13. Add correction tools for ambiguous instructor records.
14. Add instructor rights and source licensing fields.
15. Add terms of service and medical disclaimers.
16. Clean and document environment variables and secrets.
17. Add data export for customer or acquirer review.
18. Create an architecture and operational runbook.

## Data and intellectual-property inventory

Before a sale, document:

- Source code owners
- Third-party package licenses
- YouTube Data API usage
- Source-video rights
- Workout dataset rights
- Brand ownership
- Domain ownership
- Deployment credentials
- Database assets
- Analytics data
- Generated workout templates
- Parser and classifier versions
- Customer or pilot data
- Trademarks and copyrights

Do not represent source-video-derived workout data as proprietary until its rights have been reviewed.

## Acquisition value drivers

A buyer will likely pay more if the product proves:

- Strong extraction accuracy
- High workout completion rates
- Repeat use and retention
- Clear rights to source and generated data
- A reliable and documented API
- A distinctive live-player experience
- Instructor or studio distribution
- Low infrastructure cost
- Low ongoing support cost
- A scalable template or source-correction workflow
- Real customer revenue
- Strong customer and usage data
- Minimal unresolved technical debt

A buyer may pay less if the product is primarily an interface over unlicensed or unstable YouTube content.

## Validation plan before building more

### 30-day validation

- Interview 15–30 cycling users
- Interview 5–10 instructors or coaches
- Test whether users understand the generated interval preview
- Measure whether users complete a workout
- Measure whether they generate another workout
- Offer a low-cost paid pilot
- Ask whether instructors would pay to publish branded workouts

### 90-day validation

- Acquire a small set of paying users
- Measure monthly retention
- Compare paid and free feature usage
- Test one instructor or studio license
- Add integrations based on actual customer demand
- Document extraction accuracy and support cost

## Exit paths

### Asset acquisition

Sell:

- Code
- Data rights
- Templates
- Brand
- Domain
- Documentation
- Customer agreements
- Existing deployments

### SaaS acquisition

Sell the operating business, including recurring revenue, users, infrastructure, analytics, and support.

### Technology licensing

Retain the core brand while licensing:

- Extraction
- Generation
- Templates
- Frontend components
- API services

### Partnership

Partner instead of selling:

- Acquire distribution from a fitness platform
- Operate as an instructor-content tool
- Integrate with smart-bike or app ecosystems
- License selected content or technology

## Recommended next product milestones

1. Deploy a stable public MVP.
2. Add a user account and saved workout history.
3. Add billing and a free/premium boundary.
4. Add a real YouTube source-correction workflow.
5. Add rights and attribution metadata.
6. Start a 20–50 user paid pilot.
7. Add instructor pilot accounts.
8. Measure retention and commercial willingness.
9. Improve extraction where real support requests identify failures.
10. Package the API and deployment documentation for a potential buyer or partner.

## Short product pitch

> Cyc.ly turns instructor-led YouTube cycling workouts into structured interval rides. It extracts workout instructions, generates deterministic and explainable interval plans, previews the effort profile, and provides a live player with pause, skip, resume, and feedback controls.

## Short investor or acquirer pitch

> Cyc.ly is a workflow and data-transformation product for cycling fitness. It converts unstructured YouTube workout content into validated, versioned interval templates and a responsive live experience. It combines a working extraction pipeline, a rule-based generation engine, API infrastructure, and a React workout player, with a clear path to consumer subscriptions, instructor SaaS, or embedded fitness licensing.

## Important note

This repository currently demonstrates a working product and a quality-oriented implementation. It does not yet demonstrate recurring revenue, commercial data rights, a large customer base, or an audited production service. These are the areas that would need to be established before Cyc.ly could be sold or monetized credibly.
