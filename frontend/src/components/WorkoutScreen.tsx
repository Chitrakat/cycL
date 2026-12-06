import { Pause, Play, SkipForward } from "lucide-react";
import { useMemo } from "react";
import { themeByZoneColor, zoneColorFromLevel } from "../lib/zone";
import type { WorkoutSession } from "../types";
import { WorkoutOrb } from "./WorkoutOrb";

interface WorkoutScreenProps {
  session: WorkoutSession | null;
  elapsedSeconds: number;
  paused: boolean;
  onSkipZone: (secondsToSkip: number) => void;
  onTogglePause: () => void;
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

function cadenceLabel(min: number | null, max: number | null) {
  if (min === null || max === null) return "Unavailable";
  const target = Math.round((min + max) / 2);
  return min === max ? `${target} rpm` : `${target} rpm (${min}–${max})`;
}

function ftpRangeLabel(min: number | null, max: number | null) {
  if (min === null || max === null) return "Unavailable";
  return min === max ? String(min) : `${min}–${max}`;
}

export function WorkoutScreen({ session, elapsedSeconds, paused, onSkipZone, onTogglePause, eventError, onFeedback }: WorkoutScreenProps) {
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
    const next = session.segments[Math.min(currentIndex + 1, session.segments.length - 1)];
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
      nextPhase: currentIndex === session.segments.length - 1 ? null : next.role,
      zoneRemaining,
      workoutRemaining: Math.max(0, totalSeconds - workoutElapsed),
      cadenceMin: current.cadenceRpmMin,
      cadenceMax: current.cadenceRpmMax,
      intensityPercentMin: current.targetIntensityPercentMin,
      intensityPercentMax: current.targetIntensityPercentMax,
      confidence: current.confidence,
      inferred: current.inferred,
      repetition: current.repetition,
    };
  }, [elapsedSeconds, session]);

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
  const cadence = stats.cadenceMin === null || stats.cadenceMax === null
    ? null
    : Math.round((stats.cadenceMin + stats.cadenceMax) / 2);

  return (
    <div className="rounded-2xl bg-black p-4 lg:p-6">
      {eventError ? (
        <div role="alert" className="mb-4 rounded-xl border border-red-400/30 bg-red-500/10 p-3 text-sm text-red-100">
          {eventError}
        </div>
      ) : null}
      {workoutComplete ? (
        <div className="mb-4 rounded-2xl border border-cy-orange/30 bg-cy-orange/10 px-4 py-3 text-center">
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
                onClick={() => onFeedback(value)}
                className="rounded-full border border-cy-orange/40 px-3 py-2 text-sm text-cy-orange"
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      ) : null}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[minmax(280px,340px)_minmax(0,1fr)] lg:items-start">
        <div>
          <div className={`mx-auto w-[230px] rounded-xl border border-white/10 bg-black py-2 text-center text-sm tracking-[0.2em] text-cy-muted ${theme.glowClass}`}>
            NEXT: {stats.nextPhase ? phaseName(stats.nextPhase) : "FINISH"}
          </div>

          {stats.zone !== null && cadence !== null ? (
            <WorkoutOrb zone={stats.zone} zoneColor={zoneColor} rpm={cadence} paused={paused} />
          ) : (
            <div className="mx-auto mt-4 flex h-56 w-56 items-center justify-center rounded-full border border-white/10 bg-white/5 p-6 text-center text-sm text-cy-muted">
              {stats.phase ? phaseName(stats.phase) : "Target unavailable"}
            </div>
          )}
        </div>

        <div className="space-y-4">
          <div className="rounded-xl bg-cy-surface p-3">
            <div className="rounded-xl bg-cy-card p-4 text-center">
              <p className="mb-3 text-lg font-bold uppercase tracking-[0.16em] text-cy-orange">
                {stats.phase ? phaseName(stats.phase) : "Current phase"}
                {stats.repetition ? ` · Rep ${stats.repetition}` : ""}
              </p>
              <p className="text-6xl font-bold text-cy-text">{toClock(stats.zoneRemaining)}</p>
              <p className="mt-1 text-sm tracking-[0.2em] text-cy-muted">TIME IN PHASE</p>
              <p className="mt-4 text-4xl text-cy-text">{toClock(stats.workoutRemaining)}</p>
              <p className="text-sm tracking-[0.2em] text-cy-muted">TIME REMAINING</p>
              <div className="mt-5 grid grid-cols-2 gap-2 text-left">
                <Target label="% FTP" value={ftpRangeLabel(stats.intensityPercentMin, stats.intensityPercentMax)} themeColor={theme.core} />
                <Target label="Cadence" value={cadenceLabel(stats.cadenceMin, stats.cadenceMax)} />
                <Target label="RPE / zone" value={`${stats.rpe ?? "Unavailable"}${stats.trainingZone ? ` · ${stats.trainingZone}` : ""}`} />
                <Target
                  label="Target confidence"
                  value={stats.confidence === null ? "Unavailable" : `${Math.round(stats.confidence * 100)}%${stats.inferred ? " inferred" : ""}`}
                />
              </div>
            </div>
          </div>

          <div className="flex items-center justify-center gap-4">
            <button
              type="button"
              onClick={() => onSkipZone(stats.zoneRemaining)}
              disabled={workoutComplete}
              className="flex items-center gap-2 rounded-full bg-cy-orange px-5 py-4 text-black transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
              aria-label="Skip current zone"
            >
              <SkipForward className="h-6 w-6" />
              <span className="text-sm font-bold uppercase tracking-[0.18em]">Skip Zone</span>
            </button>
            <button
              type="button"
              onClick={onTogglePause}
              className="rounded-full bg-cy-orange p-4 text-black transition hover:brightness-110"
              aria-label={paused ? "Resume workout" : "Pause workout"}
            >
              {paused ? <Play className="h-7 w-7" /> : <Pause className="h-7 w-7" />}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function Target({
  label,
  value,
  themeColor,
}: {
  label: string;
  value: string;
  themeColor?: string;
}) {
  return (
    <div className="rounded-lg bg-black/25 p-3">
      <p className="text-xs uppercase tracking-[0.12em] text-cy-muted">{label}</p>
      <p className="mt-1 text-lg font-bold text-cy-text" style={themeColor ? { color: themeColor } : undefined}>
        {value}
      </p>
    </div>
  );
}
