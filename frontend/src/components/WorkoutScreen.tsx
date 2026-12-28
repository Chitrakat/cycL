import { Pause, Play, Settings, SkipForward, Square } from "lucide-react";
import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type CSSProperties,
  type KeyboardEvent as ReactKeyboardEvent,
  type PointerEvent as ReactPointerEvent,
  type ReactNode,
} from "react";
import {
  CIRCLE_STYLES,
  DEFAULT_CIRCLE_STYLE_ID,
  circleStyleById,
} from "../circleStyles/registry";
import { LIVE_WORKOUT_COPY, SEGMENT_LABEL } from "../content/liveWorkout";
import { themeByZoneColor, zoneColorFromLevel } from "../lib/zone";
import type { WorkoutSegment, WorkoutSession } from "../types";
import { Num } from "./Num";

const TIMELINE_VISIBLE_CIRCLES = 7;
const TIMELINE_DOT_SIZE_PX = 16;

interface WorkoutScreenProps {
  session: WorkoutSession | null;
  elapsedSeconds: number;
  paused: boolean;
  onSkipZone: (secondsToSkip: number) => void;
  onTogglePause: () => void;
  onStop: () => void;
  eventError: string | null;
  onFeedback: (rating: "too_easy" | "right" | "too_hard") => void;
}

function toClock(seconds: number) {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

function phaseName(role: string) {
  return role.replaceAll("_", " ");
}

function ftpRangeLabel(min: number | null, max: number | null) {
  if (min === null || max === null) return "Unavailable";
  return min === max ? String(min) : `${min}–${max}`;
}

export function WorkoutScreen({
  session,
  elapsedSeconds,
  paused,
  onSkipZone,
  onTogglePause,
  onStop,
  eventError,
  onFeedback,
}: WorkoutScreenProps) {
  const [settingsOpen, setSettingsOpen] = useState(false);
  const settingsRef = useRef<HTMLDivElement>(null);
  const [circleStyleId, setCircleStyleId] = useState(readCircleStyleId);
  const circleStyleValid = CIRCLE_STYLES.some((style) => style.id === circleStyleId);
  const selectedCircleStyleId = circleStyleValid ? circleStyleId : DEFAULT_CIRCLE_STYLE_ID;
  const circleStyle = circleStyleById(selectedCircleStyleId);

  const stats = useMemo(() => {
    if (!session) {
      return {
        zone: null,
        phase: null,
        trainingZone: null,
        rpe: null,
        nextPhase: null,
        zoneRemaining: 0,
        workoutRemaining: 0,
        cadenceMin: null,
        cadenceMax: null,
        intensityPercentMin: null,
        intensityPercentMax: null,
        confidence: null,
        inferred: null,
        repetition: null,
        currentIndex: 0,
        phaseProgress: 0,
        currentDuration: 0,
      };
    }

    const totalSeconds = Math.max(1, session.durationMinutes * 60);
    const workoutElapsed = Math.min(elapsedSeconds, totalSeconds);
    let cursor = 0;
    let currentIndex = 0;

    for (let i = 0; i < session.segments.length; i += 1) {
      const segmentEnd = cursor + session.segments[i].durationSeconds;
      if (workoutElapsed < segmentEnd) {
        currentIndex = i;
        break;
      }
      cursor = segmentEnd;
      currentIndex = Math.min(i + 1, session.segments.length - 1);
    }

    const current = session.segments[currentIndex];
    const next =
      currentIndex < session.segments.length - 1
        ? session.segments[currentIndex + 1]
        : null;
    const segmentElapsed = Math.max(0, workoutElapsed - cursor);
    const zoneRemaining =
      workoutElapsed >= totalSeconds
        ? 0
        : Math.max(0, current.durationSeconds - segmentElapsed);

    return {
      zone: current.displayZone,
      phase: current.role,
      trainingZone: current.trainingZone,
      rpe: current.rpe,
      nextPhase: next,
      zoneRemaining,
      workoutRemaining: Math.max(0, totalSeconds - workoutElapsed),
      cadenceMin: current.cadenceRpmMin,
      cadenceMax: current.cadenceRpmMax,
      intensityPercentMin: current.targetIntensityPercentMin,
      intensityPercentMax: current.targetIntensityPercentMax,
      confidence: current.confidence,
      inferred: current.inferred,
      repetition: current.repetition,
      currentIndex,
      phaseProgress: Math.min(1, segmentElapsed / current.durationSeconds),
      currentDuration: current.durationSeconds,
    };
  }, [elapsedSeconds, session]);

  useEffect(() => {
    if (!settingsOpen) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setSettingsOpen(false);
    };
    const closeOnOutsidePress = (event: PointerEvent) => {
      if (!settingsRef.current?.contains(event.target as Node)) {
        setSettingsOpen(false);
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    window.addEventListener("pointerdown", closeOnOutsidePress);
    return () => {
      window.removeEventListener("keydown", closeOnEscape);
      window.removeEventListener("pointerdown", closeOnOutsidePress);
    };
  }, [settingsOpen]);

  if (!session) {
    return (
      <div className="rounded-2xl bg-black p-6 text-center text-cy-muted">
        Generate a workout before starting a live session.
      </div>
    );
  }

  const workoutComplete = stats.workoutRemaining === 0;

  const zoneColor = zoneColorFromLevel(stats.zone ?? 1);
  const theme = themeByZoneColor(zoneColor);
  const nextZone = stats.nextPhase?.displayZone ?? 1;
  const nextZoneColor = zoneColorFromLevel(nextZone);
  const nextTheme = themeByZoneColor(nextZoneColor);
  const cadence = stats.cadenceMin === null || stats.cadenceMax === null
    ? null
    : Math.round((stats.cadenceMin + stats.cadenceMax) / 2);
  const nextCadence =
    stats.nextPhase?.cadenceRpmMin !== null &&
    stats.nextPhase?.cadenceRpmMin !== undefined &&
    stats.nextPhase?.cadenceRpmMax !== null &&
    stats.nextPhase?.cadenceRpmMax !== undefined
      ? Math.round(
          (stats.nextPhase.cadenceRpmMin + stats.nextPhase.cadenceRpmMax) / 2,
        )
      : null;
  const Circle = circleStyle.component;

  return (
    <div className="live-workout">
      <div className="live-workout__toolbar">
        <div ref={settingsRef} className="live-workout__settings">
          <button
            type="button"
            onClick={() => setSettingsOpen((open) => !open)}
            className="live-workout__icon-button"
            aria-label={LIVE_WORKOUT_COPY.settingsLabel}
            aria-expanded={settingsOpen}
          >
            <Settings aria-hidden="true" />
          </button>
          {settingsOpen ? (
            <section
              className="live-workout__settings-panel"
              aria-label={LIVE_WORKOUT_COPY.display}
              onClick={() => setSettingsOpen(false)}
            >
              <h2>{LIVE_WORKOUT_COPY.display}</h2>
              <fieldset>
                <legend>{LIVE_WORKOUT_COPY.circleStyle}</legend>
                {CIRCLE_STYLES.map((style) => (
                  <button
                    key={style.id}
                    type="button"
                    role="radio"
                    aria-checked={style.id === selectedCircleStyleId}
                    className="live-workout__style-option"
                    onClick={() => {
                      setCircleStyleId(style.id);
                      saveCircleStyleId(style.id);
                      setSettingsOpen(false);
                    }}
                  >
                    <span className="live-workout__style-indicator" aria-hidden="true">
                      {style.id === selectedCircleStyleId ? "●" : "○"}
                    </span>
                    <span>{style.label}</span>
                  </button>
                ))}
              </fieldset>
            </section>
          ) : null}
        </div>
      </div>

      {eventError ? (
        <div role="alert" className="live-workout__alert">
          {eventError}
        </div>
      ) : null}
      {workoutComplete ? (
        <div className="live-workout__complete">
          <p className="text-lg font-medium text-cy-orange">Workout complete. Nice work.</p>
          <p className="mt-2 text-sm text-cy-muted">How did the difficulty feel?</p>
          <div className="mt-2 flex justify-center gap-2">
            {([
              ["too_easy", "Too easy"],
              ["right", "Just right"],
              ["too_hard", "Too hard"],
            ] as const).map(([value, label]) => (
              <button
                key={value}
                type="button"
                onClick={() => {
                  onFeedback(value);
                  onStop();
                }}
                className="rounded-full border border-cy-orange/40 px-3 py-2 text-sm text-cy-orange"
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      ) : null}

      <div className="live-workout__layout">
        <section className="live-workout__visual" aria-label="Current zone">
          <div className="live-next">
            {stats.nextPhase ? (
              <>
                <span>{LIVE_WORKOUT_COPY.next}:</span>
                <span
                  className="live-next__dot"
                  style={{ backgroundColor: nextTheme.core }}
                  aria-hidden="true"
                />
                <Num>{nextZone}</Num>
                <span aria-hidden="true">·</span>
                <Num>{nextCadence ?? "—"}</Num> RPM
                <span aria-hidden="true">·</span>
                <Num>{toClock(stats.nextPhase.durationSeconds)}</Num>
              </>
            ) : (
              <span>{LIVE_WORKOUT_COPY.lastZone}</span>
            )}
          </div>
          {stats.zone !== null && cadence !== null ? (
            <Circle
              zone={stats.zone}
              zoneColor={zoneColor}
              targetRpm={cadence}
              phaseProgress={stats.phaseProgress}
              isPaused={paused}
            />
          ) : (
            <div className="live-circle live-circle--empty">
              {stats.phase ? phaseName(stats.phase) : "Target unavailable"}
            </div>
          )}
          {cadence !== null ? (
            <p className="live-rpm">
              <Num>{cadence}</Num> RPM
            </p>
          ) : null}
        </section>

        <section className="live-workout__readout">
          <header className="live-workout__header">
            {stats.phase ? phaseName(stats.phase) : "Current phase"} · {SEGMENT_LABEL}{" "}
            <Num>{stats.repetition ?? stats.currentIndex + 1}</Num> ·{" "}
            <Num>{toClock(stats.currentDuration)}</Num>
          </header>

          <div className="live-timers">
            <div className="live-timer live-timer--phase">
              <Num className="live-timer__value">{toClock(stats.zoneRemaining)}</Num>
              <p>{LIVE_WORKOUT_COPY.timeInPhase}</p>
            </div>
            <div className="live-timer live-timer--total">
              <Num className="live-timer__value">{toClock(stats.workoutRemaining)}</Num>
              <p>{LIVE_WORKOUT_COPY.totalTimeRemaining}</p>
            </div>
          </div>

          <div className="live-workout__stats">
            <Target
              label={LIVE_WORKOUT_COPY.relativeIntensity}
              value={ftpRangeLabel(stats.intensityPercentMin, stats.intensityPercentMax)}
              themeColor={theme.core}
            />
            <Target
              label={LIVE_WORKOUT_COPY.cadence}
              value={cadenceTargetLabel(stats.cadenceMin, stats.cadenceMax)}
              secondary={cadenceRangeLabel(stats.cadenceMin, stats.cadenceMax)}
            />
            <Target
              label={LIVE_WORKOUT_COPY.rpeZone}
              value={stats.rpe === null ? "Unavailable" : String(stats.rpe)}
              secondary={stats.trainingZone ?? undefined}
            />
          </div>

          <div className="live-workout__controls">
            <HoldButton
              durationMs={1200}
              onHold={onStop}
              ariaLabel={LIVE_WORKOUT_COPY.stopLabel}
              icon={<Square aria-hidden="true" />}
              label={LIVE_WORKOUT_COPY.holdToStop}
              className="live-control--stop"
            />
            <button
              type="button"
              onClick={onTogglePause}
              disabled={workoutComplete}
              className={`live-control live-control--pause${paused ? " live-control--resume" : ""}`}
              aria-label={paused ? LIVE_WORKOUT_COPY.resumeLabel : LIVE_WORKOUT_COPY.pauseLabel}
            >
              {paused ? <Play aria-hidden="true" /> : <Pause aria-hidden="true" />}
              <span className="live-control__label">
                {paused ? LIVE_WORKOUT_COPY.resume : LIVE_WORKOUT_COPY.pause}
              </span>
            </button>
            <HoldButton
              durationMs={800}
              onHold={() => onSkipZone(stats.zoneRemaining)}
              disabled={workoutComplete}
              ariaLabel={LIVE_WORKOUT_COPY.skipLabel}
              icon={<SkipForward aria-hidden="true" />}
              label={LIVE_WORKOUT_COPY.holdToSkip}
              className="live-control--next"
            />
          </div>
        </section>
      </div>

      <PhaseTimeline
        segments={session.segments}
        currentIndex={stats.currentIndex}
        currentProgress={stats.phaseProgress}
      />
    </div>
  );
}

function Target({
  label,
  value,
  secondary,
  themeColor,
}: {
  label: string;
  value: string;
  secondary?: string;
  themeColor?: string;
}) {
  return (
    <div className="live-stat">
      <p>{label}</p>
      <span
        className="live-stat__value num"
        style={themeColor ? { color: themeColor } : undefined}
      >
        {value}
        {secondary ? <span className="live-stat__secondary">{secondary}</span> : null}
      </span>
    </div>
  );
}

function PhaseTimeline({
  segments,
  currentIndex,
  currentProgress,
}: {
  segments: WorkoutSegment[];
  currentIndex: number;
  currentProgress: number;
}) {
  const continuousProgress =
    segments.length <= 1
      ? 1
      : Math.min(1, (currentIndex + currentProgress) / (segments.length - 1));
  const trackScale = Math.max(1, segments.length / TIMELINE_VISIBLE_CIRCLES);
  const centerProgress = 0.5 / trackScale;
  const releaseProgress = 1 - centerProgress;
  const screenPosition =
    continuousProgress <= centerProgress
      ? continuousProgress * trackScale
      : continuousProgress <= releaseProgress
        ? 0.5
        : 0.5 +
          ((continuousProgress - releaseProgress) /
            Math.max(1 - releaseProgress, Number.EPSILON)) *
            0.46;
  const trackShift = screenPosition / trackScale - continuousProgress;
  const currentColor =
    themeByZoneColor(
      zoneColorFromLevel(segments[currentIndex]?.displayZone ?? 1),
    ).core;

  return (
    <div
      className="live-timeline"
      role="img"
      aria-label={`Phase ${currentIndex + 1} of ${segments.length}`}
    >
      <div
        className="live-timeline__track"
        style={{
          "--timeline-shift": `${trackShift * 100}%`,
          "--timeline-progress": `${continuousProgress * 100}%`,
          width: `${trackScale * 100}%`,
        } as CSSProperties}
      >
        {segments.map((segment, index) => {
          const color = themeByZoneColor(zoneColorFromLevel(segment.displayZone ?? 1)).core;
          return (
            <span
              key={`${segment.blockId ?? segment.role}-${index}`}
              className="live-timeline__dot"
              style={{
                backgroundColor: color,
                opacity: index <= currentIndex ? 0.34 : 0.22,
                "--dot-size": `${TIMELINE_DOT_SIZE_PX}px`,
              } as CSSProperties}
              aria-hidden="true"
            />
          );
        })}
        <span
          className="live-timeline__current"
          style={{ backgroundColor: currentColor }}
          aria-hidden="true"
        />
      </div>
    </div>
  );
}

function HoldButton({
  durationMs,
  onHold,
  disabled = false,
  ariaLabel,
  icon,
  label,
  className = "",
}: {
  durationMs: number;
  onHold: () => void;
  disabled?: boolean;
  ariaLabel: string;
  icon: ReactNode;
  label: string;
  className?: string;
}) {
  const [progress, setProgress] = useState(0);
  const animationRef = useRef<number | null>(null);
  const startedAtRef = useRef<number | null>(null);
  const firedRef = useRef(false);

  const cancel = () => {
    if (firedRef.current && animationRef.current !== null) return;
    if (animationRef.current !== null) {
      window.cancelAnimationFrame(animationRef.current);
      animationRef.current = null;
    }
    startedAtRef.current = null;
    firedRef.current = false;
    setProgress(0);
  };

  const begin = () => {
    if (disabled || startedAtRef.current !== null) return;
    startedAtRef.current = performance.now();
    firedRef.current = false;
    const tick = (now: number) => {
      if (startedAtRef.current === null) return;
      const nextProgress = Math.min(1, (now - startedAtRef.current) / durationMs);
      setProgress(nextProgress);
      if (nextProgress >= 1) {
        if (!firedRef.current) {
          firedRef.current = true;
          animationRef.current = window.requestAnimationFrame(() => {
            animationRef.current = null;
            startedAtRef.current = null;
            firedRef.current = false;
            setProgress(0);
            onHold();
          });
          return;
        }
        animationRef.current = null;
        return;
      }
      animationRef.current = window.requestAnimationFrame(tick);
    };
    animationRef.current = window.requestAnimationFrame(tick);
  };

  useEffect(() => cancel, []);

  const onPointerDown = (event: ReactPointerEvent<HTMLButtonElement>) => {
    if (event.button !== 0) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    begin();
  };

  const onKeyDown = (event: ReactKeyboardEvent<HTMLButtonElement>) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    if (!event.repeat) begin();
  };

  return (
    <button
      type="button"
      disabled={disabled}
      className={`live-control live-control--hold ${className}`.trim()}
      aria-label={ariaLabel}
      onPointerDown={onPointerDown}
      onPointerUp={cancel}
      onPointerCancel={cancel}
      onLostPointerCapture={cancel}
      onKeyDown={onKeyDown}
      onKeyUp={(event) => {
        if (event.key === "Enter" || event.key === " ") cancel();
      }}
      onBlur={cancel}
      onContextMenu={(event) => event.preventDefault()}
    >
      <span
        className="live-control__hold-fill"
        style={{
          width: `${progress * 100}%`,
          transitionDuration: progress > 0 ? "0ms" : "120ms",
        }}
        aria-hidden="true"
      />
      <span className="live-control__content">
        {icon}
        <span className="live-control__label">{label}</span>
      </span>
    </button>
  );
}

function cadenceTargetLabel(min: number | null, max: number | null) {
  if (min === null || max === null) return "Unavailable";
  return `${Math.round((min + max) / 2)} rpm`;
}

function cadenceRangeLabel(min: number | null, max: number | null) {
  if (min === null || max === null || min === max) return undefined;
  return `(${min}–${max})`;
}

function readCircleStyleId() {
  try {
    const saved = window.localStorage.getItem("cycly.circleStyle");
    const migrated =
      saved === "home"
        ? "beat"
        : saved === "minimal"
          ? "tick"
          : saved;
    return migrated && CIRCLE_STYLES.some((style) => style.id === migrated)
      ? migrated
      : DEFAULT_CIRCLE_STYLE_ID;
  } catch {
    return DEFAULT_CIRCLE_STYLE_ID;
  }
}

function saveCircleStyleId(id: string) {
  try {
    window.localStorage.setItem("cycly.circleStyle", id);
  } catch {
    // Display preference persistence is optional.
  }
}
