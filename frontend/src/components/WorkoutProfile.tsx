import { useMemo, useState } from "react";
import { intensityMidpoint, profileZoneForSegment } from "../lib/workoutProfile";
import type { WorkoutSegment } from "../types";
import { Num } from "./Num";

interface WorkoutProfileProps {
  phases: WorkoutSegment[];
  currentIndex?: number;
  equalWidths?: boolean;
}

export function WorkoutProfile({ phases, currentIndex, equalWidths = false }: WorkoutProfileProps) {
  const [activeIndex, setActiveIndex] = useState(0);
  const summary = useMemo(() => {
    const totalSeconds = phases.reduce((sum, phase) => sum + phase.durationSeconds, 0);
    const weightedIntensity = totalSeconds
      ? phases.reduce(
          (sum, phase) => sum + intensityMidpoint(phase) * phase.durationSeconds,
          0,
        ) / totalSeconds
      : 0;
    return { totalSeconds, averageIntensity: Math.round(weightedIntensity) };
  }, [phases]);

  if (!phases.length) return null;

  const selected = phases[Math.min(activeIndex, phases.length - 1)];

  return (
    <section
      aria-label="Workout profile"
      className={`workout-profile font-sans${equalWidths ? " workout-profile--equal" : ""}`}
    >
      <div className="workout-profile__heading">
        <h3>Effort</h3>
        <p>
        <Num>{formatMinutes(summary.totalSeconds)}</Num> min
        <span aria-hidden="true"> · </span>
        <Num>{phases.length}</Num> phases
        <span aria-hidden="true"> · </span>
        <Num>{summary.averageIntensity}</Num>% FTP average
        </p>
      </div>

      <div className="workout-profile__bars">
        {phases.map((phase, index) => {
          const zone = profileZoneForSegment(phase);
          const height = Math.max(14, Math.min(100, (intensityMidpoint(phase) / 130) * 100));
          const isCurrent = currentIndex === index;
          const isActive = activeIndex === index;
          return (
            <button
              key={`${phase.blockId ?? phase.role}-${index}`}
              type="button"
              className="workout-profile__bar-button group"
              style={{ flexGrow: equalWidths ? 1 : phase.durationSeconds }}
              onClick={() => setActiveIndex(index)}
              onMouseEnter={() => setActiveIndex(index)}
              onFocus={() => setActiveIndex(index)}
              aria-label={`${formatPhase(phase.role)}, ${formatDuration(phase.durationSeconds)}`}
            >
              <span
                className={`workout-profile__bar ${isActive || isCurrent ? "opacity-100" : "opacity-70"} group-hover:opacity-100`}
                style={{
                  height: `${height}%`,
                  backgroundColor: profileBarColor(zone),
                  boxShadow: isCurrent ? "inset 0 0 0 2px #fff" : undefined,
                }}
              />
            </button>
          );
        })}
      </div>
      <div className="workout-profile__scale num" aria-hidden="true">
        <span>0</span>
        <span>{formatMinutes(summary.totalSeconds)}</span>
      </div>

      <p className="workout-profile__detail">
        <span className="capitalize">{formatPhase(selected.role)}</span>
        <span aria-hidden="true"> · </span>
        <Num>{formatDuration(selected.durationSeconds)}</Num>
        <span aria-hidden="true"> · </span>
        {formatIntensity(selected)}
        <span aria-hidden="true"> · </span>
        {formatCadence(selected)}
      </p>
    </section>
  );
}

function formatPhase(role: string) {
  return role.replaceAll("_", " ");
}

function formatMinutes(seconds: number) {
  return Math.round(seconds / 60);
}

function formatDuration(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
}

function formatIntensity(phase: WorkoutSegment) {
  const { targetIntensityPercentMin: min, targetIntensityPercentMax: max } = phase;
  if (min === null || max === null) return "FTP unavailable";
  return min === max ? <><Num>{min}</Num>% FTP</> : <><Num>{min}–{max}</Num>% FTP</>;
}

function formatCadence(phase: WorkoutSegment) {
  const { cadenceRpmMin: min, cadenceRpmMax: max } = phase;
  if (min === null || max === null) return "cadence unavailable";
  const target = Math.round((min + max) / 2);
  return <><Num>{target}</Num> rpm</>;
}

function profileBarColor(zone: number) {
  if (zone <= 1) return "#2eaa32";
  if (zone <= 2) return "#62b30f";
  if (zone <= 3) return "#8da34f";
  if (zone <= 4) return "#ff9727";
  return "#CF00B4";
}
